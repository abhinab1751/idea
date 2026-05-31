import asyncio
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional

from app.api.propagation.dependency_mapper import (
    buildDependencyGraph,
    serializeGraph,
)
from app.api.propagation.propagation_engine import runPropagationSimulation
from app.api.propagation.attack_path_engine import generateAttackPathReport
from app.api.propagation.blast_radius_engine import buildBlastRadiusReport
from app.api.monte_carlo.simulation_engine import runMonteCarloSimulation
from app.api.monte_carlo.scenario_generator import (
    generateScenario,
    generateAllScenarios,
    generateCustomScenario,
    listAvailableScenarios,
)
from app.api.mitigation.mitigation_engine import (
    applyMitigationSimulation,
    selectMitigationsForSeverity,
    rankMitigationsByImpact,
)
from app.api.mitigation.recommendation_handler import generateFullRecommendationReport
from app.api.mitigation.resilience_engine import buildResilienceReport
from app.api.graph.neo4j_manager import getNeo4jManager
from app.api.graph.graph_builder import (
    buildNeo4jGraph,
    buildGraphDataForDashboard,
    buildGraphSnapshot,
    syncPropagationResultToNeo4j,
    syncMitigationResultToNeo4j,
    exportGraphToSerializable,
)
from app.api.graph.graph_queries import (
    queryAllVendors,
    queryInfectedVendors,
    queryGraphStatistics,
    querySimulationHistory,
    querySimulationById,
    queryCriticalPathVendors,
)
from app.api.kafka_consumers.propagation_consumer import startPropagationConsumerAsync
from app.api.routers.animated_simulation_routes import router as animated_router
from app.api.ai_engine.api.websocket.live_alert_socket import router as websocket_router



class SimulateAttackRequest(BaseModel):
    attack_origin: str = Field(..., description="Origin vendor name")
    severity: str = Field(..., description="Severity level: LOW, MEDIUM, HIGH, CRITICAL")
    mitigations: Optional[List[str]] = Field(default=None)
    run_monte_carlo: Optional[bool] = Field(default=True)
    monte_carlo_iterations: Optional[int] = Field(default=500)


class CustomScenarioRequest(BaseModel):
    origin_vendor: str
    severity: str
    attack_type: str
    description: str
    iterations: Optional[int] = Field(default=500)


@asynccontextmanager
async def lifespan(app: FastAPI):
    graph = buildDependencyGraph()
    app.state.graph = graph
    try:
        manager = getNeo4jManager()
        manager.connect()
        if manager.verifyConnectivity():
            buildNeo4jGraph()
    except Exception:
        pass
    app.state.kafka_consumer_task = asyncio.create_task(startPropagationConsumerAsync())
    yield
    try:
        manager = getNeo4jManager()
        manager.disconnect()
    except Exception:
        pass


app = FastAPI(
    title="GARUDA Propagation Engine",
    description="Cyber Risk Propagation and Attack Simulation Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(animated_router)
app.include_router(websocket_router)


@app.get("/")
async def root() -> Dict:
    return {
        "service": "GARUDA Propagation Engine",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "dashboard_data": "/dashboard-data",
    }


@app.get("/health")
async def healthCheck() -> Dict:
    return {
        "status": "healthy",
        "service": "garuda-propagation-engine",
        "version": "1.0.0",
    }


@app.get("/dashboard-data")
async def getDashboardData() -> Dict:
    graph = app.state.graph
    serialized = exportGraphToSerializable(graph)
    try:
        stats = queryGraphStatistics()
    except Exception:
        stats = {}

    try:
        vendors = queryAllVendors()
    except Exception:
        from app.api.propagation.dependency_mapper import getAllNodes

        vendors = [
            {"name": node, "criticality": 0.0, "risk_score": 0.0, "severity": "NONE"}
            for node in getAllNodes(graph)
        ]

    return {
        "graph": serialized,
        "statistics": stats,
        "vendors": vendors,
        "status": {
            "api": "healthy",
            "neo4j": "available" if stats else "fallback-memory",
            "kafka": "optional",
        },
    }


@app.post("/simulate-attack")
async def simulateAttack(request: SimulateAttackRequest) -> Dict:
    graph = app.state.graph

    propagation_result = runPropagationSimulation(
        request.attack_origin, request.severity, graph
    )
    propagated_scores = propagation_result.get("propagated_scores", {})

    attack_path_report = generateAttackPathReport(
        request.attack_origin, propagated_scores, graph
    )
    attack_path = attack_path_report.get("attack_path", [request.attack_origin])

    blast_radius_report = buildBlastRadiusReport(
        request.attack_origin, request.severity, propagated_scores, graph
    )
    initial_blast_radius = blast_radius_report.get("blast_radius", 0)

    monte_carlo_result = None
    if request.run_monte_carlo:
        monte_carlo_result = runMonteCarloSimulation(
            request.attack_origin,
            request.severity,
            graph,
            iterations=request.monte_carlo_iterations or 1000,
        )

    mitigations = request.mitigations or selectMitigationsForSeverity(request.severity)
    mitigation_result = applyMitigationSimulation(
        origin_vendor=request.attack_origin,
        initial_severity=request.severity,
        propagated_scores=propagated_scores,
        mitigations=mitigations,
        graph=graph,
    )

    reduced_blast_radius = mitigation_result.get("reduced_blast_radius", 0)
    severity_after = mitigation_result.get("severity_after", request.severity)
    risk_reduction_pct = mitigation_result.get("risk_reduction_percentage", 0.0)
    mitigated_vendors = mitigation_result.get("mitigated_vendors", [])

    recommendation_report = generateFullRecommendationReport(
        request.attack_origin, request.severity, propagated_scores, graph
    )

    resilience_report = buildResilienceReport(
        request.attack_origin, request.severity, propagated_scores, graph
    )

    simulation_id = str(uuid.uuid4())
    simulation_output = {
        "attack_origin": request.attack_origin,
        "attack_path": attack_path,
        "initial_blast_radius": initial_blast_radius,
        "severity_before": request.severity,
        "mitigations": mitigations,
        "reduced_blast_radius": reduced_blast_radius,
        "severity_after": severity_after,
        "risk_reduction_percentage": risk_reduction_pct,
    }

    try:
        manager = getNeo4jManager()
        manager.createSimulationResult(simulation_id, simulation_output)
        syncPropagationResultToNeo4j(request.attack_origin, propagated_scores)
        syncMitigationResultToNeo4j(mitigated_vendors)
    except Exception:
        pass

    graph_data = buildGraphDataForDashboard(
        propagated_scores, attack_path, mitigated_vendors, graph
    )

    return {
        "simulation_id": simulation_id,
        "simulation_output": simulation_output,
        "propagation_result": propagation_result,
        "attack_path_report": attack_path_report,
        "blast_radius_report": blast_radius_report,
        "monte_carlo_result": monte_carlo_result,
        "mitigation_result": mitigation_result,
        "recommendation_report": recommendation_report,
        "resilience_report": resilience_report,
        "graph_data": graph_data,
    }


@app.get("/simulation-results")
async def getSimulationResults(limit: int = 10) -> Dict:
    try:
        results = querySimulationHistory(limit)
    except Exception:
        results = []
    return {
        "simulation_results": results,
        "total": len(results),
    }


@app.get("/simulation-results/{simulation_id}")
async def getSimulationById(simulation_id: str) -> Dict:
    try:
        result = querySimulationById(simulation_id)
    except Exception:
        result = None
    if not result:
        raise HTTPException(status_code=404, detail="Simulation result not found")
    return result


@app.get("/graph-data")
async def getGraphData() -> Dict:
    graph = app.state.graph
    serialized = exportGraphToSerializable(graph)
    try:
        stats = queryGraphStatistics()
    except Exception:
        stats = {}
    return {
        "graph": serialized,
        "statistics": stats,
    }


@app.get("/latest-threats")
async def getLatestThreats() -> Dict:
    try:
        infected = queryInfectedVendors()
        critical = queryCriticalPathVendors()
    except Exception:
        infected = []
        critical = []
    graph = app.state.graph
    fallback_events = []
    if not infected:
        from app.api.propagation.dependency_mapper import getAllNodes

        seed_vendors = getAllNodes(graph)[:5]
        severity_cycle = ["CRITICAL", "HIGH", "HIGH", "MEDIUM", "LOW"]
        for index, vendor in enumerate(seed_vendors):
            severity = severity_cycle[index % len(severity_cycle)]
            risk_score = {"CRITICAL": 9.2, "HIGH": 7.4, "MEDIUM": 5.2, "LOW": 3.1}[severity]
            fallback_events.append(
                {
                    "event_id": f"fallback-{index + 1}",
                    "vendor": vendor,
                    "event_type": "SIMULATED_PROPAGATION",
                    "severity": severity,
                    "risk_score": risk_score,
                    "confidence_score": 0.82,
                    "propagation_probability": min(0.95, risk_score / 10),
                    "affected_systems": list(graph.successors(vendor)),
                    "recommended_mitigations": selectMitigationsForSeverity(severity),
                    "executive_summary": f"{vendor} is being tracked for possible vendor-risk propagation across downstream dependencies.",
                    "timestamp": "2026-05-31T00:00:00Z",
                    "source": "GARUDA in-memory graph",
                }
            )

    return {
        "threats": infected or fallback_events,
        "infected_vendors": infected,
        "critical_path_vendors": critical,
        "total_infected": len(infected),
    }


@app.get("/vendors")
async def getAllVendors() -> Dict:
    try:
        vendors = queryAllVendors()
    except Exception:
        graph = app.state.graph
        from app.api.propagation.dependency_mapper import getAllNodes
        vendors = [{"name": n} for n in getAllNodes(graph)]
    return {
        "vendors": vendors,
        "total": len(vendors),
    }


@app.get("/scenarios")
async def getAvailableScenarios() -> Dict:
    scenarios = listAvailableScenarios()
    return {
        "scenarios": scenarios,
        "total": len(scenarios),
    }


@app.get("/scenarios/{scenario_key}")
async def runScenario(scenario_key: str, iterations: int = 500) -> Dict:
    graph = app.state.graph
    result = generateScenario(scenario_key, graph, iterations)
    if not result.get("attack_origin"):
        raise HTTPException(status_code=404, detail="Scenario not found")
    return result


@app.post("/scenarios/custom")
async def runCustomScenario(request: CustomScenarioRequest) -> Dict:
    graph = app.state.graph
    result = generateCustomScenario(
        origin_vendor=request.origin_vendor,
        severity=request.severity,
        attack_type=request.attack_type,
        description=request.description,
        graph=graph,
        iterations=int(request.iterations or 1000),
    )
    return result


@app.get("/scenarios/all/run")
async def runAllScenarios(iterations: int = 200) -> Dict:
    graph = app.state.graph
    results = generateAllScenarios(graph, iterations)
    return {
        "scenarios": results,
        "total": len(results),
        "worst_case": results[0] if results else None,
        "best_case": results[-1] if results else None,
    }


@app.get("/mitigations/rank")
async def getRankedMitigations(
    vendor: str,
    severity: str,
) -> Dict:
    graph = app.state.graph
    propagation_result = runPropagationSimulation(vendor, severity, graph)
    propagated_scores = propagation_result.get("propagated_scores", {})
    ranked = rankMitigationsByImpact(vendor, severity, propagated_scores, graph)
    return {
        "vendor": vendor,
        "severity": severity,
        "ranked_mitigations": ranked,
    }


@app.get("/resilience")
async def getResilienceReport(
    vendor: str,
    severity: str = "HIGH",
) -> Dict:
    graph = app.state.graph
    propagation_result = runPropagationSimulation(vendor, severity, graph)
    propagated_scores = propagation_result.get("propagated_scores", {})
    report = buildResilienceReport(vendor, severity, propagated_scores, graph)
    return report
### SOUMENS MAIN
def main():
    import uvicorn

    uvicorn.run("app.api.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
