from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Tuple, Any
from mindor.dsl.schema.component import GraphStoreComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import GraphStoreActionConfig
from mindor.core.foundation.variable.time import parse_time
from mindor.core.foundation.cancellation import CancellationToken
from ..base import GraphStoreDriver, GraphStoreDriverType, register_graph_store_driver
from ..base import ComponentActionContext
from .common import GraphStoreAction
import re

if TYPE_CHECKING:
    from neo4j import AsyncDriver, AsyncSession

_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

class Neo4jQueryBuilder:
    @staticmethod
    def verify_identifier(value: str, field: str) -> str:
        if not _IDENTIFIER_PATTERN.match(value):
            raise ValueError(f"Invalid {field} identifier: '{value}'")

        return value

    @staticmethod
    def build_create_node(label: str, properties: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        label = Neo4jQueryBuilder.verify_identifier(label, "label")
        property = ", ".join(f"{k}: ${k}" for k in properties.keys())
        cypher = f"CREATE (n:{label} {{{property}}}) RETURN elementId(n) AS id"

        return cypher, properties

    @staticmethod
    def build_create_relationship(rel_type: str, from_id: str, to_id: str, properties: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        rel_type = Neo4jQueryBuilder.verify_identifier(rel_type, "relationship type")
        prop_params = { f"prop_{key}": value for key, value in properties.items() }
        params: Dict[str, Any] = { "from_id": from_id, "to_id": to_id, **prop_params }

        if properties:
            property = ", ".join(f"{k}: $prop_{k}" for k in properties.keys())
            cypher = f"MATCH (a), (b) WHERE elementId(a) = $from_id AND elementId(b) = $to_id CREATE (a)-[r:{rel_type} {{{property}}}]->(b) RETURN elementId(r) AS id"
        else:
            cypher = f"MATCH (a), (b) WHERE elementId(a) = $from_id AND elementId(b) = $to_id CREATE (a)-[r:{rel_type}]->(b) RETURN elementId(r) AS id"

        return cypher, params

    @staticmethod
    def build_update_node(node_id: str, properties: Optional[Dict[str, Any]], labels: Optional[Union[str, List[str]]]) -> Optional[Tuple[str, Dict[str, Any]]]:
        clauses = []
        params: Dict[str, Any] = { "id": node_id }

        if properties:
            set_parts = []

            for key, value in properties.items():
                params[f"prop_{key}"] = value
                set_parts.append(f"n.{key} = $prop_{key}")

            clauses.append("SET " + ", ".join(set_parts))

        if labels:
            label_list = labels if isinstance(labels, list) else [labels]

            for label in label_list:
                Neo4jQueryBuilder.verify_identifier(label, "label")
                clauses.append(f"SET n:{label}")

        if not clauses:
            return None

        cypher = f"MATCH (n) WHERE elementId(n) = $id {' '.join(clauses)} RETURN n"

        return cypher, params

    @staticmethod
    def build_update_relationship(relationship_id: str, properties: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        params: Dict[str, Any] = { "id": relationship_id }
        set_parts = []

        for key, value in properties.items():
            params[f"prop_{key}"] = value
            set_parts.append(f"r.{key} = $prop_{key}")

        cypher = f"MATCH ()-[r]->() WHERE elementId(r) = $id SET {', '.join(set_parts)} RETURN r"

        return cypher, params

    @staticmethod
    def build_delete_node(node_id: str, detach: bool) -> Tuple[str, Dict[str, Any]]:
        delete_clause = "DETACH DELETE n" if detach else "DELETE n"
        cypher = f"MATCH (n) WHERE elementId(n) = $id {delete_clause}"

        return cypher, { "id": node_id }

    @staticmethod
    def build_delete_relationship(relationship_id: str) -> Tuple[str, Dict[str, Any]]:
        cypher = "MATCH ()-[r]->() WHERE elementId(r) = $id DELETE r"

        return cypher, { "id": relationship_id }

    @staticmethod
    def build_traverse(
        start_node: str,
        direction: str,
        max_depth: int,
        relationship_types: Optional[List[str]],
        node_labels: Optional[List[str]],
    ) -> Tuple[str, Dict[str, Any]]:
        rel_filter = ""

        if relationship_types:
            for rt in relationship_types:
                Neo4jQueryBuilder.verify_identifier(rt, "relationship type")

            rel_filter = ":" + "|".join(relationship_types)

        if direction == "out":
            path_pattern = f"(start)-[r{rel_filter}*1..{max_depth}]->(end)"
        elif direction == "in":
            path_pattern = f"(start)<-[r{rel_filter}*1..{max_depth}]-(end)"
        else:
            path_pattern = f"(start)-[r{rel_filter}*1..{max_depth}]-(end)"

        label_filter = ""

        if node_labels:
            for nl in node_labels:
                Neo4jQueryBuilder.verify_identifier(nl, "node label")

            label_filter = " AND (" + " OR ".join(f"ANY(l IN labels(end) WHERE l = '{label}')" for label in node_labels) + ")"

        cypher = f"MATCH p = {path_pattern} WHERE elementId(start) = $start_id{label_filter} RETURN end AS node, length(p) AS depth, [rel IN relationships(p) | type(rel)] AS relationship_types"

        return cypher, { "start_id": start_node }

class Neo4jGraphStoreAction(GraphStoreAction):
    config: GraphStoreActionConfig

    def __init__(self, owner: ComponentService, config: GraphStoreActionConfig, client: AsyncDriver, database: Optional[str]):
        super().__init__(owner, config, client)

        self.database: Optional[str] = database

    def _open_session(self) -> AsyncSession:
        return self.client.session(database=self.database)

    async def _query(
        self,
        queries: List[str],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        # Neo4j has no native multi-statement batching over a session, so run
        # each query in order and concatenate the record rows.
        bind_vars = params["bind_vars"]

        records: List[Dict[str, Any]] = []

        async with self._open_session() as session:
            for query in queries:
                result = await session.run(query, parameters=bind_vars or {})
                records.extend(await result.data())

        return records

    async def _insert(
        self,
        nodes: Optional[List[Dict[str, Any]]],
        relationships: Optional[List[Dict[str, Any]]],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        node_ids: List[str] = []
        relationship_ids: List[str] = []
        created_nodes = 0
        created_relationships = 0

        async with self._open_session() as session:
            for node in nodes or []:
                cypher, cypher_params = Neo4jQueryBuilder.build_create_node(
                    node.get("label", "Node"),
                    node.get("properties", {}),
                )
                result = await session.run(cypher, parameters=cypher_params)
                record = await result.single()

                if record:
                    node_ids.append(record["id"])

                created_nodes += 1

            for relationship in relationships or []:
                cypher, cypher_params = Neo4jQueryBuilder.build_create_relationship(
                    relationship.get("type", "RELATED_TO"),
                    relationship.get("from"),
                    relationship.get("to"),
                    relationship.get("properties", {}) or {},
                )
                result = await session.run(cypher, parameters=cypher_params)
                record = await result.single()

                if record:
                    relationship_ids.append(record["id"])

                created_relationships += 1

        return {
            "ids": node_ids + relationship_ids,
            "created_nodes": created_nodes,
            "created_relationships": created_relationships,
        }

    async def _update(
        self,
        node_ids: Optional[List[Any]],
        relationship_ids: Optional[List[Any]],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        properties = params["properties"]
        labels     = params["labels"]

        affected_rows = 0

        async with self._open_session() as session:
            for id in node_ids or []:
                built = Neo4jQueryBuilder.build_update_node(id, properties, labels)

                if built:
                    cypher, cypher_params = built
                    await session.run(cypher, parameters=cypher_params)
                    affected_rows += 1

            if properties:
                for id in relationship_ids or []:
                    cypher, cypher_params = Neo4jQueryBuilder.build_update_relationship(id, properties)
                    await session.run(cypher, parameters=cypher_params)
                    affected_rows += 1

        return { "affected_rows": affected_rows }

    async def _delete(
        self,
        node_ids: Optional[List[Any]],
        relationship_ids: Optional[List[Any]],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        detach = params["detach"]

        affected_rows = 0

        async with self._open_session() as session:
            for id in node_ids or []:
                cypher, cypher_params = Neo4jQueryBuilder.build_delete_node(id, detach)
                await session.run(cypher, parameters=cypher_params)
                affected_rows += 1

            for id in relationship_ids or []:
                cypher, cypher_params = Neo4jQueryBuilder.build_delete_relationship(id)
                await session.run(cypher, parameters=cypher_params)
                affected_rows += 1

        return { "affected_rows": affected_rows }

    async def _traverse(
        self,
        start_nodes: List[Any],
        *,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> List[Dict[str, Any]]:
        direction          = params["direction"]
        max_depth          = params["max_depth"]
        relationship_types = params["relationship_types"]
        node_labels        = params["node_labels"]

        records: List[Dict[str, Any]] = []

        async with self._open_session() as session:
            for start_node in start_nodes:
                cypher, cypher_params = Neo4jQueryBuilder.build_traverse(
                    start_node,
                    direction,
                    max_depth,
                    relationship_types,
                    node_labels,
                )
                result = await session.run(cypher, parameters=cypher_params)
                records.extend(await result.data())

        return records

@register_graph_store_driver(GraphStoreDriverType.NEO4J)
class Neo4jGraphStoreDriver(GraphStoreDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.client: Optional[AsyncDriver] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "neo4j" ]

    async def _start(self) -> None:
        self.client = self._create_client()

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        if self.client:
            await self.client.close()
            self.client = None

    async def _run(self, action: GraphStoreActionConfig, context: ComponentActionContext) -> Any:
        return await Neo4jGraphStoreAction(
            self.owner,
            action,
            self.client,
            self.config.database
        ).run(context)

    def _create_client(self) -> AsyncDriver:
        from neo4j import AsyncGraphDatabase

        auth = (self.config.username, self.config.password) if self.config.username else None
        url = self.config.url if self.config.url else f"{self.config.protocol}://{self.config.host}:{self.config.port}"

        return AsyncGraphDatabase.driver(
            url,
            auth=auth,
            connection_timeout=parse_time(self.config.timeout)
        )
