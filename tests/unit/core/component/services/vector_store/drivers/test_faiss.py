import asyncio
import importlib.util
import sys
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from mindor.dsl.schema.component import ComponentType, VectorStoreDriverType
from mindor.dsl.schema.component.impl.vector_store.impl.faiss import FaissVectorStoreComponentConfig
from mindor.dsl.schema.action import VectorStoreFilterCondition, VectorStoreFilterOperator
from mindor.dsl.schema.action.impl.vector_store.impl.faiss import (
    FaissVectorInsertActionConfig,
    FaissVectorUpdateActionConfig,
    FaissVectorSearchActionConfig,
    FaissVectorDeleteActionConfig,
)
from mindor.core.component.services.vector_store.base import VectorStoreDriverRegistry
from mindor.core.component.services.vector_store.vector_store import VectorStoreComponent
from mindor.core.component.services.vector_store.drivers.faiss import (
    FaissVectorStoreDriver,
    FaissVectorStoreAction,
    FaissIndexManager,
)

from tests.async_helpers import make_action_context, make_mock_action_owner

requires_faiss = pytest.mark.skipif(
    importlib.util.find_spec("faiss") is None,
    reason="faiss-cpu is not installed",
)


def _make_faiss_actions():
    return [
        FaissVectorInsertActionConfig(
            id="insert",
            method="insert",
            vector="${input.vector}",
            vector_id="${input.id}",
            metadata="${input.metadata}",
        ),
        FaissVectorSearchActionConfig(
            id="search",
            method="search",
            query="${input.query}",
            top_k=2,
        ),
        FaissVectorUpdateActionConfig(
            id="update",
            method="update",
            vector_id="${input.id}",
            vector="${input.vector}",
            metadata="${input.metadata}",
        ),
        FaissVectorDeleteActionConfig(
            id="delete",
            method="delete",
            vector_id="${input.id}",
        ),
    ]


def _make_faiss_component(dimension=3, metric="l2", storage_dir=None):
    config = FaissVectorStoreComponentConfig(
        type=ComponentType.VECTOR_STORE,
        driver=VectorStoreDriverType.FAISS,
        dimension=dimension,
        metric=metric,
        storage_dir=storage_dir,
        actions=_make_faiss_actions(),
    )
    return VectorStoreComponent(id="faiss_comp", config=config, global_configs=MagicMock(), machine_service=None, daemon=False)


def test_faiss_driver_registration():
    """Verify FaissVectorStoreDriver is registered in VectorStoreDriverRegistry."""
    assert VectorStoreDriverType.FAISS in VectorStoreDriverRegistry
    assert VectorStoreDriverRegistry[VectorStoreDriverType.FAISS] is FaissVectorStoreDriver


def test_vector_store_component_loads_faiss():
    """Verify VectorStoreComponent creates FaissVectorStoreDriver driver successfully."""
    config = FaissVectorStoreComponentConfig(
        type=ComponentType.VECTOR_STORE,
        driver=VectorStoreDriverType.FAISS,
        dimension=3,
    )
    global_configs = MagicMock()
    comp = VectorStoreComponent(id="faiss_comp", config=config, global_configs=global_configs, machine_service=None, daemon=False)

    assert isinstance(comp.driver, FaissVectorStoreDriver)


def test_faiss_component_init_and_setup_without_faiss(monkeypatch, tmp_path):
    """Verify constructing and setting up a FAISS component does not import faiss eagerly."""
    monkeypatch.setitem(sys.modules, "faiss", None)
    storage_dir = tmp_path / "faiss_store"
    comp = _make_faiss_component(storage_dir=str(storage_dir))

    assert not storage_dir.exists()

    with patch("mindor.core.foundation.package.installer.is_requirement_satisfied", return_value=False), \
         patch("mindor.core.foundation.package.installer.install_packages", new_callable=AsyncMock) as mock_install:
        asyncio.run(comp.setup())

    mock_install.assert_awaited_once_with(["faiss-cpu"], None)


def test_faiss_action_run_without_collection_field():
    """Verify FaissVectorStoreAction.run works for all methods without a collection config attribute."""
    async def _run():
        mgr = MagicMock()
        mgr.insert.return_value = 1
        mgr.search.return_value = [[{"id": "p1", "score": 1.0, "distance": 0.0, "vector": [1.0, 0.0], "metadata": {"tag": "a"}}]]
        mgr.update.return_value = 1
        mgr.delete.return_value = 1

        owner = make_mock_action_owner()
        lock = asyncio.Lock()
        actions = {action.id: action for action in _make_faiss_actions()}

        res_ins = await FaissVectorStoreAction(owner, actions["insert"], mgr, lock).run(
            make_action_context({"id": "p1", "vector": [1.0, 0.0], "metadata": {"tag": "a"}})
        )
        assert res_ins == {"affected_rows": 1, "status": "completed"}

        res_search = await FaissVectorStoreAction(owner, actions["search"], mgr, lock).run(
            make_action_context({"query": [1.0, 0.0]})
        )
        assert res_search[0][0]["id"] == "p1"

        res_upd = await FaissVectorStoreAction(owner, actions["update"], mgr, lock).run(
            make_action_context({"id": "p1", "vector": [0.0, 1.0], "metadata": {"tag": "b"}})
        )
        assert res_upd == {"affected_rows": 1, "status": "completed"}

        res_del = await FaissVectorStoreAction(owner, actions["delete"], mgr, lock).run(
            make_action_context({"id": "p1"})
        )
        assert res_del == {"affected_rows": 1, "status": "completed"}

    asyncio.run(_run())


@requires_faiss
def test_faiss_index_manager_insert_and_search():
    """Verify insertion and vector similarity search in FaissIndexManager."""
    mgr = FaissIndexManager(dimension=3, metric="l2")
    vectors = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    metadatas = [{"category": "A"}, {"category": "B"}]
    ids = ["doc1", "doc2"]

    count = mgr.insert(vector_ids=ids, vectors=vectors, metadatas=metadatas)
    assert count == 2

    # Query closest to doc1
    results = mgr.search(queries=[[0.9, 0.1, 0.0]], top_k=2)
    assert len(results) == 1
    assert len(results[0]) == 2
    assert results[0][0]["id"] == "doc1"
    assert results[0][0]["metadata"] == {"category": "A"}


@requires_faiss
def test_faiss_index_manager_filter():
    """Verify metadata filter in FaissIndexManager search."""
    mgr = FaissIndexManager(dimension=2, metric="l2")
    mgr.insert(
        vector_ids=["doc1", "doc2"],
        vectors=[[1.0, 0.0], [0.0, 1.0]],
        metadatas=[{"status": "active"}, {"status": "inactive"}],
    )

    cond = VectorStoreFilterCondition(field="status", operator=VectorStoreFilterOperator.EQ, value="active").model_dump()
    results = mgr.search(queries=[[1.0, 0.0]], top_k=5, filter=cond)

    assert len(results) == 1
    assert len(results[0]) == 1
    assert results[0][0]["id"] == "doc1"


@requires_faiss
def test_faiss_index_manager_update():
    """Verify vector and metadata update in FaissIndexManager."""
    mgr = FaissIndexManager(dimension=2, metric="l2")
    mgr.insert(vector_ids=["doc1"], vectors=[[1.0, 0.0]], metadatas=[{"v": 1}])

    count = mgr.update(vector_ids=["doc1"], vectors=[[0.0, 1.0]], metadatas=[{"v": 2}])
    assert count == 1

    results = mgr.search(queries=[[0.0, 1.0]], top_k=1)
    assert results[0][0]["id"] == "doc1"
    assert results[0][0]["metadata"] == {"v": 2}


@requires_faiss
def test_faiss_index_manager_delete():
    """Verify point deletion in FaissIndexManager."""
    mgr = FaissIndexManager(dimension=2, metric="l2")
    mgr.insert(vector_ids=["doc1", "doc2"], vectors=[[1.0, 0.0], [0.0, 1.0]], metadatas=[{}, {}])

    deleted = mgr.delete(vector_ids=["doc1"])
    assert deleted == 1

    results = mgr.search(queries=[[1.0, 0.0]], top_k=5)
    assert len(results[0]) == 1
    assert results[0][0]["id"] == "doc2"


@requires_faiss
def test_faiss_index_manager_persistence(tmp_path):
    """Verify index and metadata are persisted to storage_dir and reloaded."""
    storage_dir = str(tmp_path / "faiss_store")

    mgr = FaissIndexManager(dimension=3, metric="cosine", storage_dir=storage_dir)
    mgr.insert(
        vector_ids=["doc1", "doc2"],
        vectors=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        metadatas=[{"category": "A"}, {"category": "B"}],
    )

    # Reopen the store: state should be restored from disk
    reloaded = FaissIndexManager(dimension=3, metric="cosine", storage_dir=storage_dir)

    assert reloaded.index.ntotal == 2
    assert reloaded.state.metadatas == {"doc1": {"category": "A"}, "doc2": {"category": "B"}}
    assert reloaded.state.str_to_id.keys() == {"doc1", "doc2"}

    results = reloaded.search(queries=[[1.0, 0.0, 0.0]], top_k=1)
    assert results[0][0]["id"] == "doc1"
    assert results[0][0]["metadata"] == {"category": "A"}


@requires_faiss
def test_faiss_index_manager_persistence_dimension_mismatch(tmp_path):
    """Reopening with a different dimension should raise a clear error."""
    storage_dir = str(tmp_path / "faiss_store")

    mgr = FaissIndexManager(dimension=3, metric="l2", storage_dir=storage_dir)
    mgr.insert(vector_ids=["doc1"], vectors=[[1.0, 0.0, 0.0]], metadatas=[{}])

    with pytest.raises(ValueError, match="dimension"):
        FaissIndexManager(dimension=4, metric="l2", storage_dir=storage_dir)


@requires_faiss
def test_faiss_action_execution():
    """Verify FaissVectorStoreAction execution."""
    async def _run():
        mgr = FaissIndexManager(dimension=2, metric="l2")
        config = MagicMock()
        action = FaissVectorStoreAction(make_mock_action_owner(), config=config, index_manager=mgr, lock=asyncio.Lock())

        res_ins = await action._insert("coll", vector_ids=["p1"], vectors=[[0.5, 0.5]], metadatas=[{"tag": "x"}], params={}, cancellation_token=None)
        assert res_ins["affected_rows"] == 1

        res_search = await action._search("coll", queries=[[0.5, 0.5]], params={"top_k": 1}, cancellation_token=None)
        assert res_search[0][0]["id"] == "p1"

        res_del = await action._delete("coll", vector_ids=["p1"], params={}, cancellation_token=None)
        assert res_del["affected_rows"] == 1

    asyncio.run(_run())


@requires_faiss
def test_faiss_component_lifecycle_and_restart_persistence(tmp_path):
    """Verify full FAISS component lifecycle, restart reload, and all action methods."""
    comp = _make_faiss_component(metric="cosine", storage_dir=str(tmp_path / "faiss_store"))

    async def _run():
        await comp.start()
        try:
            ins = await comp.run("insert", "r1", {"id": "doc1", "vector": [1.0, 0.0, 0.0], "metadata": {"tag": "v1"}})
            assert ins == {"affected_rows": 1, "status": "completed"}
        finally:
            await comp.stop()

        await comp.start()
        try:
            found = await comp.run("search", "r3", {"query": [1.0, 0.0, 0.0]})
            assert found[0][0]["id"] == "doc1"
            assert found[0][0]["metadata"] == {"tag": "v1"}

            upd = await comp.run("update", "r4", {"id": "doc1", "vector": [0.0, 1.0, 0.0], "metadata": {"tag": "v2"}})
            assert upd == {"affected_rows": 1, "status": "completed"}

            found_after_update = await comp.run("search", "r5", {"query": [0.0, 1.0, 0.0]})
            assert found_after_update[0][0]["id"] == "doc1"
            assert found_after_update[0][0]["metadata"] == {"tag": "v2"}

            deleted = await comp.run("delete", "r6", {"id": "doc1"})
            assert deleted == {"affected_rows": 1, "status": "completed"}

            assert await comp.run("search", "r7", {"query": [0.0, 1.0, 0.0]}) == [[]]
        finally:
            await comp.stop()

    asyncio.run(_run())


@requires_faiss
def test_faiss_duplicate_start_preserves_in_memory_index():
    """Verify calling start() a second time on an in-memory FAISS component keeps existing vectors."""
    comp = _make_faiss_component()

    async def _run():
        await comp.start()
        try:
            await comp.run("insert", "r1", {"id": "doc1", "vector": [1.0, 0.0, 0.0], "metadata": {"tag": "keep"}})
            await comp.start()

            found = await comp.run("search", "r2", {"query": [1.0, 0.0, 0.0]})
            assert found[0][0]["id"] == "doc1"
            assert found[0][0]["metadata"] == {"tag": "keep"}
        finally:
            await comp.stop()

    asyncio.run(_run())
