from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Literal, Optional, Dict, List, Set, Annotated, Any
from mindor.dsl.schema.component import ModelTokenizerComponentConfig, HuggingfaceModelConfig
from mindor.core.component.base import ComponentService
from mindor.core.logger import logging
from .common import ModelTokenizerTaskDriver

class HuggingfaceModelTokenizerTaskDriver(ModelTokenizerTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "transformers" ]

    async def _load_tokenizer(self) -> None:
        self.tokenizer = await self._load_pretrained_tokenizer()

    async def _load_pretrained_tokenizer(self) -> Any:
        tokenizer_class = self._get_tokenizer_class()
        model_path = await self._provision_model(self.config.model)

        def _load() -> Any:
            tokenizer = tokenizer_class.from_pretrained(
                model_path,
                **self._get_tokenizer_params()
            )

            if tokenizer.pad_token is None:
                logging.info("Tokenizer does not have a pad_token defined. Configuring pad_token automatically.")
                self._configure_missing_pad_token(tokenizer)

            return tokenizer

        return await self._run_in_executor(_load)

    def _configure_missing_pad_token(self, tokenizer: Any) -> None:
        if tokenizer.eos_token is not None:
            tokenizer.pad_token = tokenizer.eos_token
            logging.info(f"Set pad_token to eos_token: {tokenizer.eos_token}")
        else:
            tokenizer.add_special_tokens({ "pad_token": "[PAD]" })
            logging.info("Added new pad_token: [PAD]")

    def _get_tokenizer_class(self) -> Type:
        from transformers import AutoTokenizer
        return AutoTokenizer

    def _get_tokenizer_params(self) -> Dict[str, Any]:
        params: Dict[str, Any] = {}

        if isinstance(self.config.model, HuggingfaceModelConfig):
            if self.config.model.revision:
                params["revision"] = self.config.model.revision

            if self.config.model.cache_dir:
                params["cache_dir"] = self.config.model.cache_dir

            if self.config.model.local_files_only:
                params["local_files_only"] = True

            if self.config.model.token:
                params["token"] = self.config.model.token

        if not self.config.use_fast:
            params["use_fast"] = False

        return params
