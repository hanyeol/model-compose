from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from enum import Enum
from pydantic import BaseModel, Field
from pydantic import field_validator, model_validator
from mindor.dsl.utils.path import is_local_path
from mindor.dsl.utils.url import is_url
from mindor.dsl.schema.common.url import UrlFetchConfig
from ...common import CommonComponentConfig, ComponentType

class ModelTaskType(str, Enum):
    TEXT_GENERATION             = "text-generation"
    CHAT_COMPLETION             = "chat-completion"
    TEXT_TO_TEXT                = "text-to-text"
    TEXT_CLASSIFICATION         = "text-classification"
    TEXT_EMBEDDING              = "text-embedding"
    VISION_TEXT_ENCODING        = "vision-text-encoding"
    TEXT_RERANKING              = "text-reranking"
    TYPED_DECISION              = "typed-decision"
    IMAGE_TO_TEXT               = "image-to-text"
    IMAGE_TEXT_TO_TEXT          = "image-text-to-text"
    IMAGE_GENERATION            = "image-generation"
    IMAGE_EMBEDDING             = "image-embedding"
    VIDEO_EMBEDDING             = "video-embedding"
    IMAGE_TEXT_SCORING          = "image-text-scoring"
    VIDEO_TEXT_SCORING          = "video-text-scoring"
    IMAGE_UPSCALING             = "image-upscaling"
    IMAGE_DEBLURRING            = "image-deblurring"
    IMAGE_BACKGROUND_REMOVAL    = "image-background-removal"
    IMAGE_SEGMENTATION          = "image-segmentation"
    DEPTH_ESTIMATION            = "depth-estimation"
    IMAGE_EDGE_DETECTION        = "image-edge-detection"
    TEXT_TO_VIDEO               = "text-to-video"
    IMAGE_TO_VIDEO              = "image-to-video"
    VIDEO_TO_VIDEO              = "video-to-video"
    VIDEO_UPSCALING             = "video-upscaling"
    IMAGE_TO_3D                 = "image-to-3d"
    MODEL_3D_RIGGING            = "model-3d-rigging"
    TALKING_HEAD                = "talking-head"
    LIP_SYNC                    = "lip-sync"
    OBJECT_DETECTION            = "object-detection"
    OBJECT_TRACKING             = "object-tracking"
    SHOT_BOUNDARY_DETECTION     = "shot-boundary-detection"
    FACE_DETECTION              = "face-detection"
    FACE_EMBEDDING              = "face-embedding"
    FACE_TRACKING               = "face-tracking"
    FACE_SWAP                   = "face-swap"
    FACE_EMOTION_CLASSIFICATION = "face-emotion-classification"
    ACTIVE_SPEAKER_DETECTION    = "active-speaker-detection"
    POSE_DETECTION              = "pose-detection"
    POSE_TRACKING               = "pose-tracking"
    HAND_DETECTION              = "hand-detection"
    HUMAN_MESH_RECOVERY         = "human-mesh-recovery"
    FACE_MESH_RECOVERY          = "face-mesh-recovery"
    TEXT_TO_SPEECH              = "text-to-speech"
    SPEECH_TO_TEXT              = "speech-to-text"
    AUDIO_SOURCE_SEPARATION     = "audio-source-separation"
    AUDIO_TEXT_ALIGNMENT        = "audio-text-alignment"
    VOICE_ACTIVITY_DETECTION    = "voice-activity-detection"
    SPEAKER_DIARIZATION         = "speaker-diarization"
    MUSIC_GENERATION            = "music-generation"
    MUSIC_PERFORMANCE           = "music-performance"
    MOTION_GENERATION           = "motion-generation"
    MUSIC_SOURCE_SEPARATION     = "music-source-separation"
    MUSIC_TRANSCRIPTION         = "music-transcription"
    MUSIC_BEAT_TRACKING         = "music-beat-tracking"
    MUSIC_PITCH_ESTIMATION      = "music-pitch-estimation"
    MUSIC_EMBEDDING             = "music-embedding"
    VOICE_EMBEDDING             = "voice-embedding"

class ModelDriverType(str, Enum):
    HUGGINGFACE = "huggingface"
    UNSLOTH     = "unsloth"
    VLLM        = "vllm"
    SGLANG      = "sglang"
    LLAMACPP    = "llamacpp"
    CUSTOM      = "custom"

class ModelProvider(str, Enum):
    HUGGINGFACE = "huggingface"
    LOCAL       = "local"
    NAMED       = "named"

class ModelFormat(str, Enum):
    PYTORCH     = "pytorch"
    SAFETENSORS = "safetensors" 
    ONNX        = "onnx"
    GGUF        = "gguf"
    TENSORRT    = "tensorrt"

class ModelPrecision(str, Enum):
    FLOAT32      = "float32"
    FLOAT16      = "float16"
    BFLOAT16     = "bfloat16"
    FLOAT8_E4M3  = "float8_e4m3"
    FLOAT8_E5M2  = "float8_e5m2"

class ModelQuantizationType(str, Enum):
    INT8 = "int8"
    INT4 = "int4"
    FP8  = "fp8"
    FP4  = "fp4"
    NF4  = "nf4"

class PeftAdapterType(str, Enum):
    LORA = "lora"

class DeviceMode(str, Enum):
    SINGLE = "single"
    AUTO   = "auto"

class OnDemandPriority(str, Enum):
    LOWEST  = "lowest"
    LOW     = "low"
    NORMAL  = "normal"
    HIGH    = "high"
    HIGHEST = "highest"

class DeviceDemandSpec(BaseModel):
    device: str = Field(..., description="Device the memory is required on (e.g., \"cuda:0\", \"cuda\", \"cpu\", \"mps\", \"auto\").")
    memory: Union[str, int] = Field(..., description="Memory required on this device as a size string (e.g., \"14GB\") or bytes integer.")

class CommonModelConfig(BaseModel):
    provider: ModelProvider = Field(..., description="Source the model is loaded from.")

class HuggingfaceModelConfig(CommonModelConfig):
    provider: Literal[ModelProvider.HUGGINGFACE] = ModelProvider.HUGGINGFACE
    repository: str = Field(..., description="HuggingFace Hub repository ID (e.g., meta-llama/Llama-3-8B).")
    subfolder: Optional[str] = Field(default=None, description="Subdirectory inside the repository holding the checkpoint.")
    filename: Optional[str] = Field(default=None, description="Specific file within the repository to load.")
    revision: Optional[str] = Field(default=None, description="Git revision, tag, or branch of the repository to load.")
    cache_dir: Optional[str] = Field(default=None, description="Local directory where downloaded model files are cached.")
    allow_patterns: Optional[List[str]] = Field(default=None, description="Glob patterns selecting which files to download from the repository snapshot.")
    local_files_only: Union[bool, str] = Field(default=False, description="Whether to skip network access and load only from the local cache.")
    token: Optional[str] = Field(default=None, description="HuggingFace access token used for gated or private repositories.")
    trust_remote_code: Optional[bool] = Field(default=None, description="Whether to execute custom model code shipped in the HuggingFace repository.")

class LocalModelConfig(CommonModelConfig):
    provider: Literal[ModelProvider.LOCAL] = ModelProvider.LOCAL
    path: Optional[str] = Field(default=None, description="Local filesystem path to the model file or directory.")
    url: Optional[UrlFetchConfig] = Field(default=None, description="Remote source used to download the model when the local path is missing.")
    bundled: bool = Field(default=False, description="Whether the downloaded file is an archive to extract into `path`.")

    @model_validator(mode="before")
    def inflate_url(cls, values: Dict[str, Any]):
        url = values.get("url")
        if isinstance(url, str):
            values["url"] = { "endpoint": url }
        return values

    @model_validator(mode="after")
    def validate_path_or_url(self):
        if not self.path and not self.url:
            raise ValueError("LocalModelConfig requires 'path' or 'url'.")
        return self

    def _cache_subdir(self) -> Optional[str]:
        """Cache subdirectory under `<cache_root>/models/` for this model's
        files; overridden per driver (e.g. ``wav2lip``, ``hmr2``). Returns
        ``None`` to drop files directly under the shared cache root.

        Resolved at download time so the cache root honors the remote
        process's filesystem — expanding ``~`` here would bake the host's
        home path into the config and leak to remote workers.
        """
        return None

class NamedModelConfig(CommonModelConfig):
    provider: Literal[ModelProvider.NAMED] = ModelProvider.NAMED
    name: str = Field(..., description="Pretrained model name known to the selected driver.")

ModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
        NamedModelConfig,
    ],
    Field(discriminator="provider")
]

class ModelQuantizationConfig(BaseModel):
    type: ModelQuantizationType = Field(..., description="Quantization scheme applied to model weights.")
    compute_dtype: Optional[str] = Field(default=None, description="Compute dtype used with 4-bit quantization (e.g., float16, bfloat16).")
    double_quant: bool = Field(default=True, description="Whether to apply nested quantization for 4-bit weights.")

class OnDemandConfig(BaseModel):
    priority: OnDemandPriority = Field(default=OnDemandPriority.NORMAL, description="Retention priority when memory pressure forces the model to be unloaded.")
    idle_timeout: Union[str, int, float] = Field(default="300s", description="Idle time before the model is auto-unloaded, as a duration string (e.g., \"5m\") or seconds; \"0s\" disables auto-unload.")
    cooldown_period: Union[str, int, float] = Field(default="30s", description="Window after an unload during which the model is excluded from further eviction.")
    eviction_grace_period: Union[str, int, float] = Field(default="10s", description="Window after a load during which the model is protected from eviction.")
    admission_timeout: Union[str, int, float] = Field(default="30s", description="Maximum time to wait in the residency admission queue before failing.")

class ModelSubmoduleConfig(BaseModel):
    model: ModelConfig = Field(..., description="Submodule model identifier — a HuggingFace repo ID or a local path.")
    checkpoint: Optional[str] = Field(default=None, description="Checkpoint file to load from the submodule (e.g. `models/ip-adapter_sd15.bin`).")
    precision: Optional[ModelPrecision] = Field(default=None, description="Numeric precision used for submodule weights and computation.")
    quantization: Optional[ModelQuantizationConfig] = Field(default=None, description="Weight quantization applied to this submodule; overrides the component-level `quantization` when set. Currently respected only by the MiniMax-H3 text-to-video driver.")
    low_cpu_mem_usage: Union[bool, str] = Field(default=False, description="Whether to load the submodule with reduced CPU RAM usage.")

    @model_validator(mode="before")
    def inflate_model(cls, values: Any):
        if isinstance(values, str):
            values = { "model": values }

        if isinstance(values, dict):
            # Flat shorthand: `{provider: ..., repository: ..., checkpoint: ...}`
            # desugars into `{model: {provider: ..., repository: ...}, checkpoint: ...}`.
            if "model" not in values:
                model_keys = { "provider", "repository", "path", "url", "name", "revision" }
                if any(key in values for key in model_keys):
                    extra_keys = set(cls.model_fields.keys()) - { "model" }
                    extras = { key: values.pop(key) for key in extra_keys if key in values }
                    values = { **extras, "model": values }

            model = values.get("model")
            if isinstance(model, str) and is_url(model):
                values["model"] = {
                    "provider": ModelProvider.LOCAL,
                    "url": model
                }
            elif isinstance(model, str) and is_local_path(model):
                values["model"] = {
                    "provider": ModelProvider.LOCAL,
                    "path": model
                }
            elif isinstance(model, str):
                values["model"] = {
                    "provider": ModelProvider.HUGGINGFACE,
                    "repository": model
                }

            model = values.get("model")
            if isinstance(model, dict) and "provider" not in model:
                if "name" in model:
                    model["provider"] = ModelProvider.NAMED
                elif "repository" in model:
                    model["provider"] = ModelProvider.HUGGINGFACE
                else:
                    model["provider"] = ModelProvider.LOCAL

        return values

    @model_validator(mode="before")
    def inflate_quantization(cls, values: Any):
        if isinstance(values, dict):
            quantization = values.get("quantization")
            if isinstance(quantization, str):
                values["quantization"] = { "type": quantization }
        return values

class PeftAdapterConfig(ModelSubmoduleConfig):
    type: PeftAdapterType = Field(..., description="Type of PEFT adapter to load.")
    name: str = Field(..., description="Name assigned to the adapter for reference.")

class CommonModelComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.MODEL]
    task: ModelTaskType = Field(..., description="Task the model performs.")
    driver: ModelDriverType = Field(..., description="Inference backend used to run the model.")
    model: ModelConfig = Field(..., description="Model identifier — a HuggingFace repo ID or a local path.")
    device_mode: DeviceMode = Field(default=DeviceMode.AUTO, description="Strategy for allocating the model across available devices.")
    device: str = Field(default="auto", description="Compute device the model runs on (e.g., cpu, cuda, cuda:0, mps); \"auto\" selects the best available.")
    precision: Optional[ModelPrecision] = Field(default=None, description="Numeric precision used for model weights and computation.")
    quantization: Optional[ModelQuantizationConfig] = Field(default=None, description="Quantization applied to model weights.")
    low_cpu_mem_usage: Union[bool, str] = Field(default=False, description="Whether to load the model with reduced CPU RAM usage.")
    peft_adapter: Optional[List[PeftAdapterConfig]] = Field(default=None, description="PEFT adapter(s) loaded on top of the base model; accepts a single entry or a list for stacking.")
    preload: bool = Field(default=True, description="Whether to load the model at controller startup.")
    demands: Optional[List[DeviceDemandSpec]] = Field(default=None, description="Per-device memory the model demands at load time; used by the residency manager.")
    on_demand: Union[bool, OnDemandConfig] = Field(default=False, description="Whether to load and unload the model on demand; accepts a config object for fine-tuning.")

    @model_validator(mode="before")
    def inflate_model(cls, values: Dict[str, Any]):
        default_provider = cls._default_model_provider()

        model = values.get("model")
        if isinstance(model, str) or (model is None and default_provider is not None):
            if default_provider == ModelProvider.NAMED:
                values["model"] = {
                    "provider": ModelProvider.NAMED,
                    "name": model or cls._default_model_name()
                }
            elif isinstance(model, str) and is_url(model):
                values["model"] = {
                    "provider": ModelProvider.LOCAL,
                    "url": model
                }
            elif isinstance(model, str) and is_local_path(model):
                values["model"] = {
                    "provider": ModelProvider.LOCAL,
                    "path": model
                }
            elif isinstance(model, str) or default_provider == ModelProvider.HUGGINGFACE:
                default_subfolder = cls._default_model_subfolder() if model is None else None
                values["model"] = {
                    "provider": ModelProvider.HUGGINGFACE,
                    "repository": model or cls._default_model_repository(),
                    **({"subfolder": default_subfolder} if default_subfolder is not None else {}),
                }
            else:
                values["model"] = { "provider": ModelProvider.LOCAL }

        model = values.get("model")
        if isinstance(model, dict) and "provider" not in model:
            if "name" in model:
                model["provider"] = ModelProvider.NAMED
            elif "repository" in model:
                model["provider"] = ModelProvider.HUGGINGFACE
            else:
                model["provider"] = ModelProvider.LOCAL

        return values

    @model_validator(mode="before")
    def apply_default_device_mode(cls, values: Dict[str, Any]):
        if "device_mode" not in values:
            if values.get("device") not in (None, "auto"):
                values["device_mode"] = DeviceMode.SINGLE
        return values

    @model_validator(mode="before")
    def inflate_on_demand(cls, values: Dict[str, Any]):
        on_demand = values.get("on_demand")
        if on_demand is True:
            values["on_demand"] = {}
        return values

    @model_validator(mode="before")
    def inflate_quantization(cls, values: Dict[str, Any]):
        quantization = values.get("quantization")
        if isinstance(quantization, str):
            values["quantization"] = { "type": quantization }
        return values

    @model_validator(mode="before")
    def normalize_peft_adapter(cls, values: Dict[str, Any]):
        peft_adapter = values.get("peft_adapter", None)
        if peft_adapter is not None and not isinstance(peft_adapter, list):
            values["peft_adapter"] = [ peft_adapter ]
        return values

    @model_validator(mode="before")
    def normalize_demands(cls, values: Dict[str, Any]):
        demands = values.get("demands", None)
        if demands is not None and not isinstance(demands, list):
            values["demands"] = [ demands ]
        return values

    @field_validator("precision")
    def validate_precision(cls, value: Optional[ModelPrecision]) -> Optional[ModelPrecision]:
        if value is None or cls.is_supported_precision(value):
            return value
        raise ValueError(f"{cls.__name__} does not support precision={value.value!r}")

    @model_validator(mode="after")
    def validate_demands_required(self):
        if bool(self.on_demand) and not self.demands:
            raise ValueError("'demands' is required when 'on_demand' is enabled")
        return self

    @classmethod
    def is_supported_precision(cls, precision: ModelPrecision) -> bool:
        """Whether this driver's load/inference path can honor a given precision.

        Default accepts every enum value; override in a subclass to narrow the
        set when the underlying library/backend can't honor a given dtype
        (e.g. ONNX drivers that only accept AUTO).
        """
        return True

    @classmethod
    def _default_model_provider(cls) -> Optional[ModelProvider]:
        return None

    @classmethod
    def _default_model_name(cls) -> Optional[str]:
        return None

    @classmethod
    def _default_model_repository(cls) -> Optional[str]:
        return None

    @classmethod
    def _default_model_subfolder(cls) -> Optional[str]:
        return None

class LanguageModelComponentConfig(CommonModelComponentConfig):
    fast_tokenizer: Union[bool, str] = Field(default=True, description="Whether to use the fast Rust-backed tokenizer when available.")
    max_seq_length: int = Field(default=2048, description="Maximum sequence length (in tokens) the model accepts.")
