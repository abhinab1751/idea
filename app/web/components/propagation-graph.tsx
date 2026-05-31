"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Progress } from "@/components/ui/progress";
import {
  Activity, Play, RotateCcw, Zap, AlertTriangle, Shield, GitBranch, ChevronRight
} from "lucide-react";
import { cn } from "@/lib/utils";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type GraphNode = { id: string; criticality: number; x: number; y: number; vx: number; vy: number; };
type GraphEdge = { source: string; target: string; weight: number; };
type SimResult = {
  attack_origin: string; attack_path: string[];
  initial_blast_radius: number; severity_before: string;
  mitigations: string[]; reduced_blast_radius: number;
  severity_after: string; risk_reduction_percentage: number;
};

function initNodes(w: number, h: number, baseNodes: Omit<GraphNode, "x"|"y"|"vx"|"vy">[], baseEdges: GraphEdge[]): GraphNode[] {
  const depths: Record<string, number> = {};
  if (baseNodes.length === 0) return [];
  const rootId = baseNodes[0].id;
  const queue = [{ id: rootId, depth: 0 }];
  const visited = new Set<string>();
  while (queue.length) {
    const { id, depth } = queue.shift()!;
    if (visited.has(id)) continue;
    visited.add(id); depths[id] = depth;
    baseEdges.filter(e => e.source === id).forEach(e => {
      if (!visited.has(e.target)) queue.push({ id: e.target, depth: depth + 1 });
    });
  }
  
  // For disconnected nodes, put them at depth 0
  for (const n of baseNodes) {
    if (depths[n.id] == null) depths[n.id] = 0;
  }
  
  const maxDepth = Math.max(...Object.values(depths), 0);
  const byDepth: Record<number, string[]> = {};
  for (const [id, d] of Object.entries(depths)) { byDepth[d] = byDepth[d] ?? []; byDepth[d].push(id); }
  return baseNodes.map(n => {
    const d = depths[n.id] ?? 0;
    const siblings = byDepth[d] ?? [n.id];
    const idx = siblings.indexOf(n.id);
    return { ...n, x: ((idx + 1) / (siblings.length + 1)) * w, y: ((d + 1) / (maxDepth + 2)) * h, vx: 0, vy: 0 };
  });
}

function getNodeColor(score: number | undefined, isOrigin: boolean): { fill: string; glow: string } {
  if (isOrigin) return { fill: "#ef4444", glow: "rgba(239,68,68,0.5)" };
  if (score == null || score === 0) return { fill: "#3b82f6", glow: "rgba(59,130,246,0.2)" };
  if (score >= 0.85) return { fill: "#ef4444", glow: "rgba(239,68,68,0.5)" };
  if (score >= 0.65) return { fill: "#f59e0b", glow: "rgba(245,158,11,0.5)" };
  if (score >= 0.4)  return { fill: "#8b5cf6", glow: "rgba(139,92,246,0.4)" };
  return { fill: "#10b981", glow: "rgba(16,185,129,0.3)" };
}

export function PropagationGraph() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nodesRef = useRef<GraphNode[]>([]);
  const rafRef = useRef<number>(0);
  const containerRef = useRef<HTMLDivElement>(null);
  const [dims, setDims] = useState({ w: 800, h: 500 });
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const [severity, setSeverity] = useState("CRITICAL");
  const [simResult, setSimResult] = useState<SimResult | null>(null);
  const [simLoading, setSimLoading] = useState(false);
  const [simOrigin, setSimOrigin] = useState<string | null>(null);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [graphData, setGraphData] = useState<{ nodes: Omit<GraphNode, "x"|"y"|"vx"|"vy">[], edges: GraphEdge[] } | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/graph-data`)
      .then(res => res.json())
      .then(data => {
        if (data.graph && data.graph.nodes && data.graph.edges) {
          setGraphData({ nodes: data.graph.nodes, edges: data.graph.edges });
        }
      })
      .catch(err => console.error(err));
  }, []);

  useEffect(() => {
    if (graphData) {
      nodesRef.current = initNodes(dims.w, dims.h, graphData.nodes, graphData.edges);
    }
  }, [dims, graphData]);

  useEffect(() => {
    if (!containerRef.current) return;
    const obs = new ResizeObserver(entries => {
      const { width, height } = entries[0].contentRect;
      const w = Math.max(500, width); const h = Math.max(400, height);
      setDims({ w, h }); 
    });
    obs.observe(containerRef.current);
    return () => obs.disconnect();
  }, []);

  const draw = useCallback(() => {
    const canvas = canvasRef.current; if (!canvas) return;
    const ctx = canvas.getContext("2d"); if (!ctx) return;
    const { w, h } = dims; const nodes = nodesRef.current;
    const edges = graphData?.edges || [];

    for (let iter = 0; iter < 4; iter++) {
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[j].x - nodes[i].x; const dy = nodes[j].y - nodes[i].y;
          const dist = Math.sqrt(dx*dx + dy*dy) || 1;
          const f = 3500 / (dist * dist);
          nodes[i].vx -= (dx/dist)*f; nodes[i].vy -= (dy/dist)*f;
          nodes[j].vx += (dx/dist)*f; nodes[j].vy += (dy/dist)*f;
        }
      }
      for (const e of edges) {
        const s = nodes.find(n => n.id === e.source); const t = nodes.find(n => n.id === e.target);
        if (!s || !t) continue;
        const dx = t.x-s.x; const dy = t.y-s.y; const dist = Math.sqrt(dx*dx+dy*dy)||1;
        const f = (dist - 130) * 0.04 * e.weight;
        s.vx += (dx/dist)*f; s.vy += (dy/dist)*f;
        t.vx -= (dx/dist)*f; t.vy -= (dy/dist)*f;
      }
      for (const n of nodes) {
        n.vx += (w/2 - n.x)*0.004; n.vy += (h/2 - n.y)*0.004;
        n.vx *= 0.75; n.vy *= 0.75;
        n.x = Math.max(52, Math.min(w-52, n.x+n.vx));
        n.y = Math.max(52, Math.min(h-52, n.y+n.vy));
      }
    }

    ctx.clearRect(0, 0, w, h);

    // Background grid
    ctx.strokeStyle = "rgba(255,255,255,0.03)";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 40) { ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,h); ctx.stroke(); }
    for (let y = 0; y < h; y += 40) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(w,y); ctx.stroke(); }

    // Edges
    for (const edge of edges) {
      const s = nodes.find(n => n.id === edge.source);
      const t = nodes.find(n => n.id === edge.target);
      if (!s || !t) continue;
      const sScore = scores[s.id]; const tScore = scores[t.id];
      const active = (sScore != null && sScore > 0) && (tScore != null && tScore > 0);
      ctx.beginPath(); ctx.moveTo(s.x, s.y); ctx.lineTo(t.x, t.y);
      ctx.lineWidth = active ? edge.weight * 3 : 1;
      if (active) {
        const g = ctx.createLinearGradient(s.x,s.y,t.x,t.y);
        g.addColorStop(0,"rgba(239,68,68,0.8)"); g.addColorStop(1,"rgba(245,158,11,0.6)");
        ctx.strokeStyle = g;
      } else {
        ctx.strokeStyle = "rgba(255,255,255,0.06)";
      }
      ctx.stroke();
      // arrowhead
      const ang = Math.atan2(t.y-s.y, t.x-s.x);
      const ax = t.x - Math.cos(ang)*22; const ay = t.y - Math.sin(ang)*22;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(ax - Math.cos(ang-0.45)*9, ay - Math.sin(ang-0.45)*9);
      ctx.lineTo(ax - Math.cos(ang+0.45)*9, ay - Math.sin(ang+0.45)*9);
      ctx.closePath();
      ctx.fillStyle = active ? "rgba(239,68,68,0.7)" : "rgba(255,255,255,0.08)";
      ctx.fill();
    }

    // Nodes
    for (const node of nodes) {
      const score = scores[node.id];
      const isOrigin = node.id === simOrigin;
      const isInfected = score != null && score > 0;
      const isHov = node.id === hoveredNode;
      const isSel = node.id === selectedNode;
      const { fill, glow } = getNodeColor(score, isOrigin);
      const r = 9 + node.criticality * 11;

      if (isInfected || isOrigin || isHov) {
        ctx.beginPath(); ctx.arc(node.x, node.y, r * 2.8, 0, Math.PI*2);
        const rg = ctx.createRadialGradient(node.x, node.y, 0, node.x, node.y, r*2.8);
        rg.addColorStop(0, glow); rg.addColorStop(1, "transparent");
        ctx.fillStyle = rg; ctx.fill();
      }
      ctx.beginPath(); ctx.arc(node.x, node.y, r, 0, Math.PI*2);
      ctx.fillStyle = fill + (isInfected || isOrigin ? "dd" : "55");
      ctx.fill();
      ctx.beginPath(); ctx.arc(node.x, node.y, r, 0, Math.PI*2);
      ctx.strokeStyle = isSel||isHov ? "rgba(255,255,255,0.9)" : isOrigin ? fill : isInfected ? fill+"99" : "rgba(255,255,255,0.15)";
      ctx.lineWidth = isSel||isHov ? 2.5 : 1.5; ctx.stroke();

      if (score != null && score > 0) {
        ctx.font = `bold ${Math.max(8, r*0.55)}px Inter,sans-serif`;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillStyle = "white"; ctx.fillText(Math.round(score*100)+"", node.x, node.y);
      }
      ctx.font = `${isHov||isSel?"600 ":"400 "}${Math.max(9,8+node.criticality*2)}px Inter,sans-serif`;
      ctx.textAlign = "center"; ctx.textBaseline = "top";
      ctx.fillStyle = isInfected||isOrigin ? "rgba(255,255,255,0.95)" : "rgba(255,255,255,0.45)";
      ctx.fillText(node.id, node.x, node.y+r+5);
    }
    rafRef.current = requestAnimationFrame(draw);
  }, [dims, scores, simOrigin, hoveredNode, selectedNode, graphData]);

  useEffect(() => {
    cancelAnimationFrame(rafRef.current);
    rafRef.current = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(rafRef.current);
  }, [draw]);

  const getNodeAt = (cx: number, cy: number) => {
    const canvas = canvasRef.current; if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    const scaleX = dims.w / rect.width; const scaleY = dims.h / rect.height;
    const x = (cx - rect.left) * scaleX; const y = (cy - rect.top) * scaleY;
    return nodesRef.current.find(n => Math.hypot(n.x-x, n.y-y) < 9+n.criticality*11+6) ?? null;
  };

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const n = getNodeAt(e.clientX, e.clientY);
    setSelectedNode(n?.id ?? null);
  };
  const handleMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const n = getNodeAt(e.clientX, e.clientY);
    setHoveredNode(n?.id ?? null);
    if (canvasRef.current) canvasRef.current.style.cursor = n ? "pointer" : "default";
  };

  const runSimulation = async () => {
    if (!selectedNode) return;
    setSimLoading(true); setSimOrigin(selectedNode); setScores({});
    try {
      const res = await fetch(`${API_BASE}/simulate-attack`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ attack_origin: selectedNode, severity, run_monte_carlo: false }),
      });
      const data = await res.json();
      
      if (!res.ok) {
        throw new Error(data.detail || "Simulation failed");
      }
      
      const raw: Record<string,number> = {};
      data.graph_data?.nodes?.forEach((n: any) => {
        if (n.infected || n.risk_score > 0) {
          raw[n.id] = n.risk_score || 0.1;
        }
      });
      raw[selectedNode] = 1.0;
      const entries = Object.entries(raw).sort((a,b) => b[1]-a[1]);
      
      const mitigations = data.post_mitigation_resilience?.mitigations_applied || [];
      const initBlast = data.graph_data?.infected_count || Object.keys(raw).length;
      const mitigatedCount = data.graph_data?.mitigated_count || 0;
      
      setSimResult({
        attack_origin: selectedNode,
        attack_path: data.graph_data?.attack_path || [selectedNode],
        initial_blast_radius: initBlast,
        severity_before: severity,
        mitigations: mitigations,
        reduced_blast_radius: Math.max(0, initBlast - mitigatedCount),
        severity_after: data.resilience_rating === "STRONG" ? "LOW" : data.resilience_rating === "MODERATE" ? "MEDIUM" : "HIGH",
        risk_reduction_percentage: (data.post_mitigation_resilience?.resilience_improvement || 0) * 100,
      });

      let i = 0;
      const iv = setInterval(() => {
        if (i >= entries.length) { clearInterval(iv); return; }
        const [id, sc] = entries[i]; setScores(p => ({...p,[id]:sc})); i++;
      }, 100);
    } catch {
      // Demo fallback
      const demo: Record<string,number> = {[selectedNode]: 1.0};
      const edges = graphData?.edges || [];
      edges.filter(e => e.source === selectedNode).forEach(e => { demo[e.target] = e.weight * 0.75; });
      edges.filter(e => demo[e.source] != null).forEach(e => { if (!demo[e.target]) demo[e.target] = demo[e.source] * e.weight * 0.65; });
      const entries = Object.entries(demo).sort((a,b)=>b[1]-a[1]);
      let i=0; const iv = setInterval(() => {
        if (i>=entries.length){clearInterval(iv);return;}
        const [id,sc]=entries[i]; setScores(p=>({...p,[id]:sc})); i++;
      }, 120);
      setSimResult({
        attack_origin: selectedNode, attack_path: [selectedNode],
        initial_blast_radius: Object.keys(demo).length, severity_before: severity,
        mitigations: ["Isolate vendor access","Rotate credentials","Enable audit trail","Notify security team"],
        reduced_blast_radius: Math.floor(Object.keys(demo).length*0.4),
        severity_after: "MEDIUM", risk_reduction_percentage: 48.5,
      });
    } finally { setSimLoading(false); }
  };

  const reset = () => { setSimResult(null); setSimOrigin(null); setScores({}); setSelectedNode(null); };

  const infectedCount = Object.values(scores).filter(s => s > 0).length;
  const sevColors: Record<string,string> = { LOW:"text-green-400", MEDIUM:"text-purple-400", HIGH:"text-yellow-400", CRITICAL:"text-red-400" };
  const sevBg: Record<string,string> = { LOW:"bg-green-500/10 border-green-500/20", MEDIUM:"bg-purple-500/10 border-purple-500/20", HIGH:"bg-yellow-500/10 border-yellow-500/20", CRITICAL:"bg-red-500/10 border-red-500/20" };
  const nodeInfo = selectedNode ? nodesRef.current.find(n=>n.id===selectedNode) : null;

  return (
    <div className="flex gap-4" style={{ height: "calc(100vh - 220px)", minHeight: 500 }}>
      {/* Canvas — flex-1 min-w-0 allows it to shrink */}
      <div ref={containerRef} className="flex-1 min-w-0 relative rounded-xl border border-border/50 overflow-hidden bg-card/20">
        <canvas ref={canvasRef} width={dims.w} height={dims.h} onClick={handleClick} onMouseMove={handleMove} className="absolute inset-0 w-full h-full" />
        {/* Legend */}
        <div className="absolute bottom-3 left-3 flex gap-3 px-3 py-1.5 rounded-full bg-black/60 backdrop-blur border border-border/40">
          {[{c:"bg-blue-500",l:"Normal"},{c:"bg-green-500",l:"Low Risk"},{c:"bg-purple-500",l:"Medium"},{c:"bg-yellow-500",l:"High"},{c:"bg-red-500",l:"Critical"}].map(({c,l})=>(
            <div key={l} className="flex items-center gap-1.5">
              <div className={cn("w-2 h-2 rounded-full",c)} />
              <span className="text-xs text-muted-foreground">{l}</span>
            </div>
          ))}
        </div>
        {/* Infected counter */}
        <AnimatePresence>
          {infectedCount > 0 && (
            <motion.div initial={{opacity:0,y:-10}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-10}}
              className="absolute top-3 left-3 flex items-center gap-2 px-3 py-1.5 rounded-full bg-red-500/10 border border-red-500/20 backdrop-blur">
              <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
              <span className="text-xs font-semibold text-red-400">{infectedCount} nodes affected</span>
            </motion.div>
          )}
        </AnimatePresence>
        {/* Hint */}
        {!selectedNode && (
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none text-center">
            <p className="text-muted-foreground/40 text-sm">Click a node to select attack origin</p>
          </div>
        )}
      </div>

      {/* Right sidebar — shrink-0 prevents it being squashed */}
      <div className="w-72 shrink-0 flex flex-col gap-0" style={{ maxHeight: "calc(100vh - 220px)" }}>

        {/* Scrollable card stack */}
        <div className="flex-1 min-h-0 overflow-y-auto flex flex-col gap-3 pb-3">
          {/* Controls */}
          <Card className="border-border/50 bg-card/60 backdrop-blur shrink-0">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-semibold flex items-center gap-2">
                <Zap className="w-4 h-4 text-yellow-400" /> Simulation Control
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Attack Severity</p>
                <div className="grid grid-cols-2 gap-1.5">
                  {["LOW","MEDIUM","HIGH","CRITICAL"].map(s=>(
                    <button key={s} onClick={()=>setSeverity(s)}
                      className={cn("text-xs font-bold py-1.5 rounded-md border transition-all", severity===s ? sevBg[s]+" "+sevColors[s] : "border-border/30 text-muted-foreground hover:border-border")}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Origin Node</p>
                {selectedNode
                  ? <Badge variant="outline" className="text-blue-400 border-blue-400/30 bg-blue-400/10 text-xs">{selectedNode}</Badge>
                  : <p className="text-xs text-muted-foreground italic">Click a node on the graph</p>
                }
              </div>
            </CardContent>
          </Card>

          {/* Node info */}
          <AnimatePresence mode="wait">
            {nodeInfo && (
              <motion.div key={nodeInfo.id} initial={{opacity:0,x:20}} animate={{opacity:1,x:0}} exit={{opacity:0,x:20}} className="shrink-0">
                <Card className="border-border/50 bg-card/60 backdrop-blur">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-semibold flex items-center gap-2">
                      <GitBranch className="w-4 h-4 text-blue-400" /> Node Details
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {[
                      {l:"Vendor", v: nodeInfo.id},
                      {l:"Criticality", v: (nodeInfo.criticality*100).toFixed(0)+"%"},
                      {l:"Downstream", v: (graphData?.edges || []).filter(e=>e.source===nodeInfo.id).length+" links"},
                      {l:"Upstream", v: (graphData?.edges || []).filter(e=>e.target===nodeInfo.id).length+" links"},
                      ...(scores[nodeInfo.id]!=null ? [{l:"Infection Score", v: (scores[nodeInfo.id]*100).toFixed(1)+"%", red:true}] : []),
                    ].map(({l,v,red})=>(
                      <div key={l} className="flex justify-between items-center py-1.5 border-b border-border/20 last:border-0">
                        <span className="text-xs text-muted-foreground">{l}</span>
                        <span className={cn("text-xs font-semibold",red?"text-red-400":"text-foreground")}>{v}</span>
                      </div>
                    ))}
                    <div className="mt-2">
                      <p className="text-xs text-muted-foreground mb-1">Criticality</p>
                      <Progress value={nodeInfo.criticality*100} className="h-1.5" />
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Simulation Results */}
          <AnimatePresence>
            {simResult && (
              <motion.div initial={{opacity:0,y:20}} animate={{opacity:1,y:0}} exit={{opacity:0,y:20}} className="shrink-0">
                <Card className="border-red-500/20 bg-red-500/5 backdrop-blur">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-semibold flex items-center gap-2 text-red-400">
                      <AlertTriangle className="w-4 h-4" /> Simulation Results
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="grid grid-cols-2 gap-2">
                      <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-2">
                        <p className="text-xs text-muted-foreground">Blast Radius</p>
                        <p className="text-lg font-bold text-red-400">{simResult.initial_blast_radius}</p>
                      </div>
                      <div className="rounded-lg bg-green-500/10 border border-green-500/20 p-2">
                        <p className="text-xs text-muted-foreground">After Mitig.</p>
                        <p className="text-lg font-bold text-green-400">{simResult.reduced_blast_radius}</p>
                      </div>
                      <div className="rounded-lg bg-blue-500/10 border border-blue-500/20 p-2">
                        <p className="text-xs text-muted-foreground">Risk Reduction</p>
                        <p className="text-lg font-bold text-blue-400">{simResult.risk_reduction_percentage.toFixed(1)}%</p>
                      </div>
                      <div className="rounded-lg bg-purple-500/10 border border-purple-500/20 p-2">
                        <p className="text-xs text-muted-foreground">After Severity</p>
                        <p className={cn("text-sm font-bold",sevColors[simResult.severity_after]||"text-foreground")}>{simResult.severity_after}</p>
                      </div>
                    </div>
                    <Separator className="bg-border/30" />
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Attack Path</p>
                      <div className="flex flex-wrap gap-1">
                        {simResult.attack_path.slice(0,5).map((n,i)=>(
                          <span key={n} className="flex items-center gap-0.5">
                            {i>0 && <ChevronRight className="w-3 h-3 text-red-500" />}
                            <Badge variant="outline" className="text-xs px-1.5 py-0.5 border-border/30">{n}</Badge>
                          </span>
                        ))}
                        {simResult.attack_path.length>5 && <Badge variant="outline" className="text-xs">+{simResult.attack_path.length-5}</Badge>}
                      </div>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">
                        <Shield className="w-3 h-3 inline mr-1" />Mitigations
                      </p>
                      {simResult.mitigations.slice(0,4).map(m=>(
                        <div key={m} className="flex items-start gap-1.5 py-1 text-xs text-green-400 border-b border-border/20 last:border-0">
                          <span className="mt-0.5">✓</span><span>{m}</span>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* ── Sticky action footer — always visible ── */}
        <div className="shrink-0 pt-3 flex flex-col gap-2 border-t border-border/40 bg-background/60 backdrop-blur">
          <Button
            className="w-full"
            disabled={!selectedNode || simLoading}
            onClick={runSimulation}
            variant="destructive"
            size="sm"
          >
            <Play className="w-3 h-3 mr-1.5" />
            {simLoading ? "Simulating…" : "Run Attack Simulation"}
          </Button>
          <AnimatePresence>
            {simOrigin && (
              <motion.div initial={{opacity:0,height:0}} animate={{opacity:1,height:"auto"}} exit={{opacity:0,height:0}} className="overflow-hidden">
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full text-muted-foreground border-border/50 hover:text-foreground hover:border-border"
                  onClick={reset}
                >
                  <RotateCcw className="w-3 h-3 mr-1.5" /> Reset Graph
                </Button>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

      </div>
    </div>

  );
}
