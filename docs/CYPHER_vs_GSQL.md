# Cypher (Neo4j) to GSQL cheat sheet

For people who already know Neo4j. Examples use this repo's schema.

## Mental model

| | Cypher | GSQL |
|---|---|---|
| Style | Declarative pattern matching | Set-based, step by step (plus pattern syntax in v3) |
| Unit of work | A row of bound variables | A **set of vertices** passed between SELECT statements |
| Aggregation | `count()`, `collect()` in RETURN | **Accumulators** (`SumAccum`, `SetAccum`, ...) updated during traversal |
| Schema | Optional, labels on nodes | **Required**, defined up front |
| Queries | Sent as text each time | **Compiled and installed**, called by name with parameters |
| Multi-hop | `-[*1..5]->` | `WHILE`/`FOREACH` loop over a frontier set |

## Side by side

**Neighbors of one account**
```cypher
MATCH (a:Account {account_id:$acct})-[:USES_DEVICE]->(d:Device) RETURN d
```
```gsql
Start = {acct};
Devs  = SELECT d FROM Start:a -(USES_DEVICE>)- Device:d;
PRINT Devs;
```

**Accounts sharing a device (2 hops)**
```cypher
MATCH (a:Account {account_id:$acct})-[:USES_DEVICE]->(d)<-[:USES_DEVICE]-(p:Account)
WHERE p <> a RETURN DISTINCT p
```
```gsql
Devs  = SELECT d FROM Start:a -(USES_DEVICE>)- Device:d;
Peers = SELECT p FROM Devs:d -(rev_USES_DEVICE>)- Account:p WHERE p != acct;
```
Note `rev_USES_DEVICE`: GSQL walks an edge backwards using its declared reverse edge.

**Count and filter (devices with 3+ accounts)**
```cypher
MATCH (d:Device)<-[:USES_DEVICE]-(a:Account)
WITH d, count(a) AS n WHERE n >= 3 RETURN d, n
```
```gsql
SumAccum<INT> @n;
Hubs = SELECT d FROM AllDevices:d -(rev_USES_DEVICE>)- Account:a
       ACCUM d.@n += 1
       HAVING d.@n >= 3;
```
`@n` lives on each device vertex; `ACCUM` runs in parallel for every edge traversed.

**Variable-length path (cycle detection)**
```cypher
MATCH p=(a:Account {account_id:$acct})-[:TRANSFER*1..5]->(a) RETURN p
```
GSQL has no `*1..5`; instead you loop a frontier (see `q04_transfer_cycle.gsql`). It looks longer, but you control exactly what is remembered per hop, which is what makes it scale on huge graphs.

**Algorithms**
| Neo4j GDS | TigerGraph |
|---|---|
| `gds.pageRank` | `tg_pagerank` in the GSQL Graph Algorithm library |
| `gds.louvain` | `tg_louvain` |
| `gds.wcc` | `tg_wcc` (see exercise 4 in the README) |

## Things that trip people up

1. **Schema first.** You cannot just `CREATE` data; define vertex and edge types, then load.
2. **Edges are typed and directed, with reverse edges declared at creation.** Forgetting `REVERSE_EDGE` means no backward traversal.
3. **Multiple edges between the same pair** need a `DISCRIMINATOR`, otherwise the second one overwrites the first.
4. **Accumulators are not normal variables.** `+=` merges values (sum, union, min...) and is safe in parallel; reading a value inside the same `ACCUM` sees the previous state.
5. **Install before you call.** `INSTALL QUERY` compiles to C++, so the first install is slow, but every call afterwards is fast.
