from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from pydantic import BaseModel, Field
from mindor.dsl.schema.action import SqliteKeyValueStoreActionConfig
from .common import CommonKeyValueStoreComponentConfig, KeyValueStoreDriverType

class SqliteKeyValueStoreComponentConfig(CommonKeyValueStoreComponentConfig):
    driver: Literal[KeyValueStoreDriverType.SQLITE]
    path: str = Field(default="kv-store.sqlite", description="Filesystem path to the SQLite database file; ':memory:' uses an in-memory database.")
    table: str = Field(default="kv_store", description="Name of the table used to store key-value entries.")
    pool_size: int = Field(default=5, ge=1, description="Number of SQLite connections pooled for concurrent access.")
    actions: List[SqliteKeyValueStoreActionConfig] = Field(default_factory=list)
