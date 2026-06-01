import time

from app.services.execution_plan_analyzer import ExecutionPlanAnalyzer


SMALL_SQLPLAN = """<?xml version="1.0" encoding="utf-8"?>
<ShowPlanXML xmlns="http://schemas.microsoft.com/sqlserver/2004/07/showplan" Version="1.539">
  <BatchSequence>
    <Batch>
      <Statements>
        <StmtSimple StatementText="SELECT * FROM dbo.Users" StatementSubTreeCost="1.25">
          <QueryPlan>
            <MissingIndexes>
              <MissingIndexGroup Impact="82.5">
                <MissingIndex Database="[db]" Schema="[dbo]" Table="[Users]" />
              </MissingIndexGroup>
            </MissingIndexes>
            <RelOp NodeId="0" PhysicalOp="Table Scan" LogicalOp="Table Scan" EstimatedTotalSubtreeCost="1.25" EstimateRows="1000">
              <TableScan>
                <Object Database="[db]" Schema="[dbo]" Table="[Users]" />
              </TableScan>
            </RelOp>
            <RelOp NodeId="1" PhysicalOp="Key Lookup" LogicalOp="Key Lookup" EstimatedTotalSubtreeCost="0.2" EstimateRows="25">
              <IndexScan>
                <Object Database="[db]" Schema="[dbo]" Table="[Users]" Index="[PK_Users]" />
              </IndexScan>
            </RelOp>
            <RelOp NodeId="2" PhysicalOp="Parallelism" LogicalOp="Repartition Streams" EstimatedTotalSubtreeCost="0.1" EstimateRows="25" />
            <RelOp NodeId="3" PhysicalOp="Index Scan" LogicalOp="Index Scan" EstimatedTotalSubtreeCost="0.3" EstimateRows="25">
              <Warnings>
                <SortSpillDetails GrantedMemoryKb="1024" UsedMemoryKb="4096" />
              </Warnings>
            </RelOp>
          </QueryPlan>
        </StmtSimple>
      </Statements>
    </Batch>
  </BatchSequence>
</ShowPlanXML>
"""


def test_small_sqlplan_parses_quickly_and_detects_core_issues():
    analyzer = ExecutionPlanAnalyzer()

    started_at = time.monotonic()
    result = analyzer.analyze_xml(SMALL_SQLPLAN)
    elapsed = time.monotonic() - started_at

    issue_types = {issue.issue_type for issue in result.issues}
    assert elapsed < 2
    assert result.statement_count == 1
    assert result.estimated_subtree_cost == 1.25
    assert "table_scan" in issue_types
    assert "index_scan" in issue_types
    assert "key_lookup" in issue_types
    assert "missing_index" in issue_types
    assert "parallelism_issue" in issue_types
    assert "sort_warning" in issue_types
    assert "tempdb_spill" in issue_types


def test_malformed_sqlplan_returns_partial_fallback():
    analyzer = ExecutionPlanAnalyzer()

    result = analyzer.analyze_xml("<ShowPlanXML><broken></ShowPlanXML>")

    assert result.plan_score == 0
    assert result.issues
    assert result.issues[0].issue_type == "execution_plan"
