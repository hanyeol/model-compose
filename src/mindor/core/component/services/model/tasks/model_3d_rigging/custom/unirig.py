from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import UniRigModel3DRiggingModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, UniRigModel3DRiggingModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.flash_attn import flash_attn_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.files import get_temporary_path
from ......action.media import MediaInputPathResolver
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import Model3DRiggingTaskAction
import os, shutil, tempfile, yaml

if TYPE_CHECKING:
    import torch

class UniRigModel3DRiggingTaskAction(Model3DRiggingTaskAction):
    config: UniRigModel3DRiggingModelActionConfig
    driver: UniRigModel3DRiggingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: UniRigModel3DRiggingModelActionConfig,
        driver: UniRigModel3DRiggingTaskDriver,
        repo_root: str,
        model_path: str,
        device: torch.device,
    ):
        super().__init__(owner, config, driver)

        self.repo_root: str = repo_root
        self.model_path: str = model_path
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        return_mesh     = await context.render_scalar(self.config.return_mesh, bool)
        return_skeleton = await context.render_scalar(self.config.return_skeleton, bool)
        return_skin     = await context.render_scalar(self.config.return_skin, bool)

        if not any((return_mesh, return_skeleton, return_skin)):
            raise ValueError("At least one of 'return_mesh', 'return_skeleton', or 'return_skin' must be true.")

        params.update({
            "return_mesh":     return_mesh,
            "return_skeleton": return_skeleton,
            "return_skin":     return_skin,
        })

        return params

    async def _rig_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []

        for (model_3d,) in inputs:
            if cancellation_token is not None and cancellation_token.is_cancelled():
                break

            if not isinstance(model_3d, MediaSource):
                raise ValueError("UniRig requires a 'model_3d' value that resolves to a 3D model source.")

            source_path, _ = await MediaInputPathResolver().resolve(model_3d, default_format=model_3d.format)

            def _rig(source_path: str = source_path) -> Dict[str, Any]:
                return self._rig(source_path, params)

            results.append(await self._run_in_executor(_rig))

        return results

    def _rig(self, source_path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        work_dir = tempfile.mkdtemp(prefix="unirig_")

        try:
            seed = params["seed"] if params["seed"] is not None else 12345
            npz_dir = os.path.join(work_dir, "npz")
            skeleton_fbx = os.path.join(work_dir, "skeleton.fbx")
            skin_fbx = os.path.join(work_dir, "skin.fbx")
            mesh_path = get_temporary_path("glb") if params["return_mesh"] else None

            # UniRig's `run.py` and its task YAMLs reference every component
            # config (`configs/data/*.yaml`, `configs/model/*.yaml`, ...) via
            # paths resolved against `os.getcwd()`. Point cwd at the bundled
            # install root for the full pipeline so those resolve. Serialized
            # by `max_concurrent_count: 1`; concurrent requests would race the
            # process-global cwd.
            last_cwd = os.getcwd()

            try:
                os.chdir(self.repo_root)

                self._predict(
                    "configs/task/quick_inference_skeleton_articulationxl_ar_256.yaml",
                    source_path, skeleton_fbx, npz_dir, work_dir, seed,
                )

                self._predict(
                    "configs/task/quick_inference_unirig_skin.yaml",
                    source_path, skin_fbx, npz_dir, work_dir, seed,
                )

                if mesh_path is not None:
                    self._merge_predictions(source_path, mesh_path, npz_dir)
            finally:
                os.chdir(last_cwd)

            result: Dict[str, Any] = {}

            if mesh_path is not None:
                result["mesh"] = Model3DStreamResource(
                    FileStreamResource(mesh_path, auto_delete=True),
                    format="glb",
                    filename="mesh.glb",
                )

            if params["return_skeleton"]:
                skeleton_fbx = shutil.move(skeleton_fbx, get_temporary_path("fbx"))
                result["skeleton"] = Model3DStreamResource(
                    FileStreamResource(skeleton_fbx, auto_delete=True),
                    format="fbx",
                    filename="skeleton.fbx",
                )

            if params["return_skin"]:
                skin_fbx = shutil.move(skin_fbx, get_temporary_path("fbx"))
                result["skin"] = Model3DStreamResource(
                    FileStreamResource(skin_fbx, auto_delete=True),
                    format="fbx",
                    filename="skin.fbx",
                )

            return result
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _predict(
        self,
        task_path: str,
        input_path: str,
        output_path: str,
        npz_dir: str,
        work_dir: str,
        seed: int,
    ) -> None:
        # Mirrors UniRig's `run.py` predict path for a single mesh. Each stage
        # instantiates its own tokenizer/model/system and runs one
        # `trainer.predict` call; Lightning loads the checkpoint lazily via
        # `ckpt_path` so there is no model to hold between stages.
        from unirig.src.inference.download import download
        from unirig.src.data.extract import get_files
        from unirig.src.data.dataset import UniRigDatasetModule, DatasetConfig
        from unirig.src.data.datapath import Datapath
        from unirig.src.data.transform import TransformConfig
        from unirig.src.tokenizer.spec import TokenizerConfig
        from unirig.src.tokenizer.parse import get_tokenizer
        from unirig.src.model.parse import get_model
        from unirig.src.system.parse import get_system, get_writer
        import lightning as L
        import torch

        torch.set_float32_matmul_precision("high")
        L.seed_everything(seed, workers=True)

        task = self._load_boxed_config(task_path)

        files = get_files(
            data_name=task.components.data_name,
            inputs=input_path,
            input_dataset_dir=None,
            output_dataset_dir=npz_dir,
            force_override=True,
            warning=False,
        )
        datapath = Datapath(files=[f[1] for f in files], cls=None)

        data_config = self._load_boxed_config(os.path.join("configs/data", task.components.data))
        transform_config = self._load_boxed_config(os.path.join("configs/transform", task.components.transform))

        tokenizer_config = task.components.get("tokenizer", None)

        if tokenizer_config is not None:
            tokenizer_config = self._load_boxed_config(os.path.join("configs/tokenizer", tokenizer_config))
            tokenizer_config = TokenizerConfig.parse(config=tokenizer_config)

        predict_dataset_config = DatasetConfig.parse(config=data_config.predict_dataset_config).split_by_cls()
        predict_transform_config = TransformConfig.parse(config=transform_config.predict_transform_config)

        model_config_name = task.components.get("model", None)

        if model_config_name is not None:
            model_config = self._load_boxed_config(os.path.join("configs/model", model_config_name))
            tokenizer = get_tokenizer(config=tokenizer_config) if tokenizer_config is not None else None
            model = get_model(tokenizer=tokenizer, **model_config)
        else:
            model = None

        data = UniRigDatasetModule(
            process_fn=None if model is None else model._process_fn,
            predict_dataset_config=predict_dataset_config,
            predict_transform_config=predict_transform_config,
            tokenizer_config=tokenizer_config,
            debug=False,
            data_name=task.components.get("data_name", "raw_data.npz"),
            datapath=datapath,
            cls=None,
        )

        callbacks = []
        writer_config = task.get("writer", None)

        if writer_config is not None:
            writer_config["npz_dir"] = npz_dir
            writer_config["output_dir"] = None
            writer_config["output_name"] = output_path
            writer_config["user_mode"] = True
            callbacks.append(get_writer(**writer_config, order_config=predict_transform_config.order_config))

        system_config_name = task.components.get("system", None)

        if system_config_name is not None:
            system_config = self._load_boxed_config(os.path.join("configs/system", system_config_name))
            system = get_system(
                **system_config,
                model=model,
                optimizer_config=None,
                loss_config=None,
                scheduler_config=None,
                steps_per_epoch=1,
            )
        else:
            system = None

        ckpt_path = download(task.get("resume_from_checkpoint", None))

        # Pin `default_root_dir` to the request-scoped work dir so Lightning's
        # `lightning_logs/` and any other framework-level artifacts don't pile
        # up under the bundled UniRig install root (our current cwd).
        trainer = L.Trainer(
            callbacks=callbacks,
            logger=None,
            default_root_dir=work_dir,
            **task.get("trainer", {}),
        )
        trainer.predict(system, datamodule=data, ckpt_path=ckpt_path, return_predictions=False)

    def _merge_predictions(self, source_path: str, output_path: str, npz_dir: str) -> None:
        # Port of `src/inference/merge.py`'s per-mesh entry: skeleton stage
        # writes `predict_skeleton.npz` and skin stage writes `predict_skin.npz`
        # under `<npz_dir>/<stem>/`; both are consumed to rebind weights onto
        # the source mesh and export the final GLB.
        from unirig.src.data.raw_data import RawData, RawSkin
        from unirig.src.inference.merge import merge

        stem = os.path.splitext(os.path.basename(source_path))[0]
        per_mesh_dir = os.path.join(npz_dir, stem)
        skeleton_npz = os.path.join(per_mesh_dir, "predict_skeleton.npz")
        skin_npz = os.path.join(per_mesh_dir, "predict_skin.npz")

        raw_skin = RawSkin.load(path=skin_npz)
        raw_data = RawData.load(path=skeleton_npz)

        merge(
            path=source_path,
            output_path=output_path,
            vertices=raw_skin.vertices,
            joints=raw_skin.joints,
            skin=raw_skin.skin,
            parents=raw_data.parents,
            names=raw_data.names,
            tails=raw_data.tails,
            add_root=False,
            is_vrm=(raw_data.cls == "vroid"),
        )

    @staticmethod
    def _load_boxed_config(path: str) -> Any:
        # UniRig's task/data/transform/tokenizer/model/system YAMLs are dotted-
        # accessed throughout its codebase (`task.components.data`, ...), so
        # every config file goes through `Box` instead of a plain dict.
        from box import Box

        if not path.endswith(".yaml"):
            path += ".yaml"

        return Box(yaml.safe_load(open(path, "r")))

class UniRigModel3DRiggingTaskDriver(ModelTaskDriver):
    config: UniRigModel3DRiggingModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.repo_root: Optional[str] = None
        self.model_path: Optional[str] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch>=2.3.1", "torchvision"),
            *flash_attn_requirements("torch>=2.3.1", "flash-attn"),
            "numpy==1.26.4",
            "lightning",
            "transformers",
            "accelerate",
            "trimesh",
            "huggingface_hub",
            "pyyaml",
            "python-box",
            "einops",
            "timm",
            "omegaconf",
            "safetensors",
            "scipy",
            "tqdm",
            "psutil",
            "fast-simplification",
            "open3d",
            "bpy",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("unirig", revision="6793c6640ff0"):
            # UniRig ships source at the repo root (no setup.py); bundle its
            # Python tree + task YAMLs under a `unirig` package so `src.X`
            # imports get rewritten to `unirig.src.X` and the task YAMLs stay
            # reachable via the bundled `unirig/configs/` tree.
            await install_package_from_github(
                "unirig",
                "https://github.com/VAST-AI-Research/UniRig.git",
                revision="6793c6640ff0",
                bundle=("unirig", [ "src", "configs" ]),
            )

    async def _load_model(self) -> None:
        import unirig

        self.repo_root = os.path.dirname(unirig.__file__)

        # Prefetch the UniRig weight snapshot into the HuggingFace cache so the
        # per-stage `download()` call in `unirig.src.inference.download` resolves
        # without reaching the network on the hot path.
        self.model_path = await self._provision_model(self.config.model, prefetch=True)
        self.device = self._resolve_device(self.config.device)

    async def _unload_model(self) -> None:
        self.repo_root = None
        self.model_path = None
        self.device = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await UniRigModel3DRiggingTaskAction(
            self.owner,
            action,
            self,
            self.repo_root,
            self.model_path,
            self.device,
        ).run(context)
