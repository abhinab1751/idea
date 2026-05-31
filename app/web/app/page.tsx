"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, RefObject } from "react";
import { motion, AnimatePresence } from "framer-motion";

// shadcn
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";

// lucide icons
import {
  Activity, AlertTriangle, ArrowDown, ArrowRight, ArrowUp,
  Bell, ChevronRight, Download, Eye, Filter, LayoutGrid,
  Minus, Plus, Radio, Search, Settings, Share2, Shield,
  ShieldAlert, Siren, TrendingUp, User, Wifi, WifiOff, Zap, GitMerge,
} from "lucide-react";

import { cn } from "@/lib/utils";
import { PropagationGraph } from "@/components/propagation-graph";

// ─── Types ────────────────────────────────────────────────────────────────────

type Alert = {
  id: number; title: string; source: string;
  severity: "critical" | "high" | "medium"; vendor: string;
  time: string; status: "open" | "triaged" | "mitigating";
};

type Vendor = {
  name: string; tier: string; score: number; trend: string; exposure: string;
};

type BackendVendor = {
  name?: string; vendor?: string; criticality?: number; risk_score?: number; severity?: string;
};
type BackendThreat = {
  event_id?: string; vendor?: string; event_type?: string; severity?: string;
  risk_score?: number; source?: string; timestamp?: string; executive_summary?: string;
};

// ─── Static fallback data ─────────────────────────────────────────────────────

const VENDORS: Vendor[] = [
  { name: "CloudServe",       tier: "Critical", score: 32, trend: "down",  exposure: "Data security" },
  { name: "AuthProvider",     tier: "Elevated", score: 58, trend: "flat",  exposure: "Identity & Auth" },
  { name: "StorageAPI",       tier: "Stable",   score: 72, trend: "up",    exposure: "Storage / CDN" },
  { name: "LoggingService",   tier: "Stable",   score: 84, trend: "down",  exposure: "Observability" },
  { name: "PaymentAPI",       tier: "Elevated", score: 91, trend: "up",    exposure: "Financial ops" },
  { name: "IdentityService",  tier: "Critical", score: 32, trend: "flat",  exposure: "Directory" },
  { name: "FraudSystem",      tier: "Elevated", score: 58, trend: "flat",  exposure: "Compliance" },
];

const ALERT_SEEDS: Omit<Alert, "id" | "time" | "status">[] = [
  { title: "Vendor data breach protocol triggered", source: "Dark Web Chatter", severity: "critical", vendor: "CloudServe" },
  { title: "API keys detected on exploit forum",    source: "ExploitHub",        severity: "critical", vendor: "AuthProvider" },
  { title: "Supply chain disruption at logistics",  source: "News Aggregator",   severity: "high",     vendor: "StorageAPI" },
  { title: "Executive leadership change flagged",   source: "Regulatory Filing", severity: "medium",   vendor: "PaymentAPI" },
];

const RISK_DIMS = [["Cyber",78],["Finance",62],["Ops",54],["Reg",45],["Legal",39]];
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function makeAlert(id: number): Alert {
  const seed = ALERT_SEEDS[id % ALERT_SEEDS.length];
  return { ...seed, id, time: "just now", status: id % 3 === 0 ? "mitigating" : id % 2 === 0 ? "triaged" : "open" };
}

// ─── Page ─────────────────────────────────────────────────────────────────────

type View = "command" | "propagation" | "deep-dive" | "incidents";

const NAV: { id: View; label: string; icon: React.ReactNode }[] = [
  { id: "command",     label: "Command Center",     icon: <LayoutGrid className="w-4 h-4" /> },
  { id: "propagation", label: "Propagation Graph",  icon: <GitMerge   className="w-4 h-4" /> },
  { id: "deep-dive",   label: "Vendor Deep-Dive",   icon: <Eye         className="w-4 h-4" /> },
  { id: "incidents",   label: "Incident Response",  icon: <Siren       className="w-4 h-4" /> },
];

export default function Home() {
  const [view, setView]                 = useState<View>("command");
  const [alerts, setAlerts]             = useState<Alert[]>([makeAlert(1), makeAlert(2), makeAlert(3)]);
  const [posture, setPosture]           = useState(76);
  const [connected, setConnected]       = useState(false);
  const [selectedVendor, setSelected]   = useState("CloudServe");
  const [vendors, setVendors]           = useState<Vendor[]>(VENDORS);
  const [mode, setMode]                 = useState<"connecting"|"live"|"demo">("connecting");
  const [summary, setSummary]           = useState({ vendors: 1204, critical: 12, stable: 980 });
  const [loading, setLoading]           = useState(true);

  // ── Data polling ──
  useEffect(() => {
    let cancelled = false;
    async function refresh() {
      try {
        const [dr, tr, vr] = await Promise.all([
          fetch(`${API_BASE}/dashboard-data`, { cache: "no-store" }),
          fetch(`${API_BASE}/latest-threats`,  { cache: "no-store" }),
          fetch(`${API_BASE}/vendors`,          { cache: "no-store" }),
        ]);
        if (!dr.ok || !tr.ok || !vr.ok) throw new Error("non-OK");
        const dashboard = await dr.json();
        const threatPl  = await tr.json();
        const vendorPl  = await vr.json();
        if (cancelled) return;

        const bvs: BackendVendor[] = vendorPl.vendors ?? dashboard.vendors ?? [];
        const threats: BackendThreat[] = threatPl.threats ?? [];

        const mapped: Vendor[] = bvs.slice(0,8).map((v,i)=>{
          const rs = Math.round((v.risk_score??v.criticality??0)*(v.risk_score&&v.risk_score>10?1:10));
          const score = rs>0 ? Math.max(18,Math.min(96,100-rs)) : VENDORS[i%VENDORS.length].score;
          const sev = (v.severity??(score<45?"Critical":score<70?"Elevated":"Stable")).toLowerCase();
          return { name:v.name??v.vendor??VENDORS[i%VENDORS.length].name, tier:sev==="critical"?"Critical":sev==="high"?"Elevated":"Stable", score, trend:i%3===0?"down":i%2===0?"up":"flat", exposure:VENDORS[i%VENDORS.length].exposure };
        });

        const als: Alert[] = threats.slice(0,6).map((t,i)=>({
          id: Number(String(t.event_id??i).replace(/\D/g,""))||Date.now()+i,
          title: t.executive_summary??t.event_type??"Vendor risk detected",
          source: t.source??"GARUDA",
          severity: ((t.severity??"HIGH").toLowerCase()==="critical"?"critical":(t.severity??"HIGH").toLowerCase()==="medium"?"medium":"high") as Alert["severity"],
          vendor: t.vendor??mapped[i%Math.max(mapped.length,1)]?.name??"Unknown",
          time: t.timestamp ? new Date(t.timestamp).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}) : "live",
          status: (i===0?"open":i%2===0?"mitigating":"triaged") as Alert["status"],
        }));

        const cc = als.filter(a=>a.severity==="critical").length||12;
        setVendors(mapped.length?mapped:VENDORS);
        setAlerts(als.length?als:[makeAlert(1),makeAlert(2),makeAlert(3)]);
        setSummary({ vendors:vendorPl.total??mapped.length??1204, critical:threatPl.total_infected||cc, stable:Math.max(0,(vendorPl.total??1204)-cc) });
        setPosture(Math.round(100-((als[0]?.severity==="critical"?28:18)+cc)));
        setMode("live");
      } catch {
        if (!cancelled) setMode("demo");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    refresh();
    const bi = setInterval(refresh, 5000);
    const di = setInterval(()=>{
      if (mode==="live") return;
      setAlerts(cur=>{ const n=makeAlert(Date.now()); return [n,...cur].slice(0,5).map((a,i)=>({...a,time:i===0?"just now":`${i*7}m ago`})); });
      setPosture(v=>Math.max(62,Math.min(89,v+(Math.random()>0.55?1:-1))));
    }, 4200);
    return ()=>{ cancelled=true; clearInterval(bi); clearInterval(di); };
  }, [mode]);

  // ── WebSocket ──
  useEffect(()=>{
    const protocol = window.location.protocol==="https:"?"wss":"ws";
    const ws = new WebSocket(`${protocol}://${new URL(API_BASE).host}/live-alerts`);
    ws.onopen = ()=>setConnected(true);
    ws.onclose = ws.onerror = ()=>setConnected(false);
    ws.onmessage = e=>{ try{ const m=JSON.parse(e.data); if(m.type==="ALERT") setAlerts(c=>[m.payload,...c].slice(0,5)); }catch{} };
    return ()=>ws.close();
  },[]);

  const selectedVendorData = useMemo(()=>vendors.find(v=>v.name===selectedVendor)??vendors[0]??VENDORS[0],[selectedVendor,vendors]);

  return (
    <div className="min-h-screen bg-background" style={{
      backgroundImage:"radial-gradient(circle at 20% 50%, rgba(59,130,246,0.06) 0%,transparent 25%),radial-gradient(circle at 80% 20%,rgba(239,68,68,0.04) 0%,transparent 25%)"
    }}>
      {/* Top Bar */}
      <TopBar connected={connected} mode={mode} />

      <div className="flex h-[calc(100vh-64px)]">
        {/* Sidebar */}
        <Sidebar view={view} setView={setView} />

        {/* Main content */}
        <main className="flex-1 overflow-auto p-6">
          <AnimatePresence mode="wait">
            {view === "command" && (
              <motion.div key="command" initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-12}} transition={{duration:0.25}}>
                <CommandCenter alerts={alerts} posture={posture} summary={summary} vendors={vendors} loading={loading} selectedVendor={selectedVendor} setSelectedVendor={setSelected} setView={setView} />
              </motion.div>
            )}
            {view === "propagation" && (
              <motion.div key="propagation" initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-12}} transition={{duration:0.25}} className="h-full flex flex-col gap-4">
                <div>
                  <Badge variant="outline" className="text-red-400 border-red-400/30 bg-red-400/10 mb-3">Attack Propagation Engine</Badge>
                  <h1 className="text-3xl font-bold tracking-tight">Risk Graph</h1>
                  <p className="text-muted-foreground mt-1">Simulate vendor attack propagation across the dependency graph</p>
                </div>
                <PropagationGraph />
              </motion.div>
            )}
            {view === "deep-dive" && (
              <motion.div key="deep-dive" initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-12}} transition={{duration:0.25}}>
                <VendorDeepDive vendor={selectedVendorData} alerts={alerts} mode={mode} setView={setView} />
              </motion.div>
            )}
            {view === "incidents" && (
              <motion.div key="incidents" initial={{opacity:0,y:12}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-12}} transition={{duration:0.25}}>
                <IncidentCenter alerts={alerts} />
              </motion.div>
            )}
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}

// ─── TopBar ───────────────────────────────────────────────────────────────────

function TopBar({ connected, mode }: { connected: boolean; mode: string }) {
  return (
    <header className="h-16 flex items-center justify-between px-6 border-b border-border/50 bg-card/30 backdrop-blur sticky top-0 z-50">
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center font-black text-white text-lg shadow-lg shadow-blue-600/30">G</div>
        <div>
          <p className="text-sm font-bold leading-none">Garuda AI</p>
          <p className="text-xs text-muted-foreground mt-0.5">Continuous Vendor Monitoring</p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <div className={cn("flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-medium",
          connected ? "bg-green-500/10 border-green-500/20 text-green-400" : "bg-yellow-500/10 border-yellow-500/20 text-yellow-400")}>
          {connected ? <Wifi className="w-3 h-3" /> : <WifiOff className="w-3 h-3" />}
          {connected ? "Live socket" : mode === "connecting" ? "Connecting…" : "Demo mode"}
          <span className={cn("w-1.5 h-1.5 rounded-full animate-pulse", connected ? "bg-green-400" : "bg-yellow-400")} />
        </div>
        <Button variant="outline" size="sm" className="gap-2 h-8">
          <Download className="w-3 h-3" /> Export
        </Button>
        <Button variant="outline" size="sm" className="gap-2 h-8">
          <Share2 className="w-3 h-3" /> Share
        </Button>
      </div>
    </header>
  );
}

// ─── Sidebar ──────────────────────────────────────────────────────────────────

function Sidebar({ view, setView }: { view: View; setView: (v: View) => void }) {
  return (
    <aside className="w-56 border-r border-border/50 bg-card/20 flex flex-col">
      <div className="p-4">
        <Button className="w-full gap-2 bg-blue-600 hover:bg-blue-700 text-white shadow-lg shadow-blue-600/20" size="sm">
          <Plus className="w-4 h-4" /> New Assessment
        </Button>
      </div>
      <nav className="flex-1 px-3 space-y-1">
        {NAV.map(({ id, label, icon }) => (
          <button key={id} onClick={() => setView(id)}
            className={cn("w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all text-left",
              view === id ? "bg-blue-600/15 text-blue-400 border border-blue-600/20" : "text-muted-foreground hover:text-foreground hover:bg-accent")}>
            <span className={cn("transition-colors", view === id ? "text-blue-400" : "text-muted-foreground")}>{icon}</span>
            {label}
            {view === id && <ChevronRight className="w-3 h-3 ml-auto text-blue-400" />}
          </button>
        ))}
      </nav>
      <div className="p-3 border-t border-border/50 space-y-1">
        {[{icon:<Settings className="w-4 h-4"/>,label:"Settings"},{icon:<User className="w-4 h-4"/>,label:"Support"}].map(({icon,label})=>(
          <button key={label} className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-muted-foreground hover:text-foreground hover:bg-accent transition-all">
            {icon}{label}
          </button>
        ))}
      </div>
    </aside>
  );
}

// ─── CommandCenter ────────────────────────────────────────────────────────────

function CommandCenter({ alerts, posture, summary, vendors, loading, selectedVendor, setSelectedVendor, setView }: {
  alerts: Alert[]; posture: number; summary: { vendors: number; critical: number; stable: number };
  vendors: Vendor[]; loading: boolean; selectedVendor: string;
  setSelectedVendor: (v: string) => void; setView: (v: View) => void;
}) {
  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-start justify-between">
        <div>
          <Badge variant="outline" className="text-red-400 border-red-400/30 bg-red-400/10 mb-3">Risk Command Center</Badge>
          <h1 className="text-3xl font-bold tracking-tight">Risk Command</h1>
          <p className="text-muted-foreground mt-1">Real-time global vendor threat monitoring and automated response orchestration.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" className="gap-2"><Download className="w-4 h-4"/>Export Log</Button>
          <Button size="sm" className="gap-2 bg-yellow-500 hover:bg-yellow-600 text-black font-semibold"><Bell className="w-4 h-4"/>Acknowledge All</Button>
        </div>
      </div>

      {/* Alert ticker */}
      <div className="rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-2.5 flex items-center gap-3 overflow-hidden">
        <div className="flex items-center gap-2 shrink-0">
          <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
          <span className="text-xs font-bold text-red-400 uppercase tracking-wider">Alerts</span>
        </div>
        <Separator orientation="vertical" className="h-4 bg-red-500/20" />
        <div className="overflow-hidden flex-1">
          <motion.div className="flex gap-8 text-xs text-muted-foreground whitespace-nowrap"
            animate={{ x: [0, -500] }} transition={{ duration: 20, repeat: Infinity, ease: "linear" }}>
            {[...alerts, ...alerts].map((a,i) => (
              <span key={i} className="shrink-0">
                <span className="text-red-400 font-semibold">{a.vendor}</span>: {a.title}
              </span>
            ))}
          </motion.div>
        </div>
      </div>

      {/* Main grid */}
      <div className="grid grid-cols-12 gap-6">
        {/* Global Posture */}
        <div className="col-span-3">
          <Card className="border-border/50 bg-card/60 backdrop-blur h-full">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center gap-2">
                <Shield className="w-4 h-4 text-blue-400" /> Global Posture
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col items-center gap-4">
              {loading ? <Skeleton className="w-36 h-36 rounded-full" /> : (
                <div className="score-ring w-36 h-36" style={{"--score":`${posture*3.6}deg`} as CSSProperties}>
                  <div className="flex flex-col items-center">
                    <span className="text-4xl font-black tabular-nums">{posture}</span>
                    <span className="text-xs text-muted-foreground uppercase tracking-widest mt-1">Score</span>
                  </div>
                </div>
              )}
              <div className="w-full grid grid-cols-3 gap-2">
                {[
                  {label:"Monitored",value:summary.vendors.toLocaleString(),color:"text-foreground"},
                  {label:"Critical",value:summary.critical.toLocaleString(),color:"text-red-400"},
                  {label:"Stable",value:summary.stable.toLocaleString(),color:"text-blue-400"},
                ].map(({label,value,color})=>(
                  <div key={label} className="text-center p-2 rounded-lg bg-accent/50">
                    <p className={cn("text-lg font-bold tabular-nums",color)}>{value}</p>
                    <p className="text-xs text-muted-foreground mt-0.5">{label}</p>
                  </div>
                ))}
              </div>
              <Separator className="bg-border/50 w-full" />
              <div className="w-full space-y-1.5">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Category Heatmap</p>
                <div className="grid grid-cols-2 gap-2">
                  {[
                    {label:"Cyber",     count:"45 alerts", color:"bg-red-500/10 border-red-500/20 text-red-300"},
                    {label:"Financial", count:"12 alerts", color:"bg-yellow-500/10 border-yellow-500/20 text-yellow-300"},
                    {label:"Legal",     count:"3 alerts",  color:"bg-card border-border/50 text-muted-foreground"},
                    {label:"Ops",       count:"8 alerts",  color:"bg-card border-border/50 text-muted-foreground"},
                  ].map(({label,count,color})=>(
                    <div key={label} className={cn("rounded-lg border p-2",color)}>
                      <p className="text-xs font-bold">{label}</p>
                      <p className="text-xs opacity-70">{count}</p>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Vendor Table */}
        <div className="col-span-6">
          <Card className="border-border/50 bg-card/60 backdrop-blur h-full">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-blue-400" /> Top-tier Vendors
                </CardTitle>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" className="h-7 gap-1 text-xs"><Filter className="w-3 h-3"/>Filter</Button>
                  <Button variant="outline" size="sm" className="h-7 gap-1 text-xs"><Search className="w-3 h-3"/>Search</Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow className="border-border/50 hover:bg-transparent">
                    <TableHead className="text-xs text-muted-foreground pl-4">Entity Name</TableHead>
                    <TableHead className="text-xs text-muted-foreground">Risk Tier</TableHead>
                    <TableHead className="text-xs text-muted-foreground">Score</TableHead>
                    <TableHead className="text-xs text-muted-foreground">Trend</TableHead>
                    <TableHead className="text-xs text-muted-foreground">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {(loading ? Array(5).fill(null) : vendors).map((v, i) => (
                    loading ? (
                      <TableRow key={i} className="border-border/30">
                        <TableCell className="pl-4"><Skeleton className="h-4 w-28" /></TableCell>
                        <TableCell><Skeleton className="h-5 w-16 rounded-full" /></TableCell>
                        <TableCell><Skeleton className="h-4 w-8" /></TableCell>
                        <TableCell><Skeleton className="h-4 w-6" /></TableCell>
                        <TableCell><Skeleton className="h-7 w-16 rounded" /></TableCell>
                      </TableRow>
                    ) : (
                      <TableRow key={v.name}
                        className={cn("border-border/30 cursor-pointer transition-colors",
                          selectedVendor===v.name ? "bg-blue-500/5 border-l-2 border-l-blue-500" : "hover:bg-accent/30")}
                        onClick={()=>{setSelectedVendor(v.name);setView("deep-dive");}}>
                        <TableCell className="pl-4 font-medium">
                          <div className="flex items-center gap-2">
                            <div className={cn("risk-dot w-2.5 h-2.5",v.score<40?"bg-red-500 shadow-sm shadow-red-500/50":v.score<70?"bg-yellow-500 shadow-sm shadow-yellow-500/50":"bg-slate-500")} />
                            {v.name}
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline" className={cn("text-xs",
                            v.tier==="Critical"?"border-red-500/30 bg-red-500/10 text-red-400":
                            v.tier==="Elevated"?"border-yellow-500/30 bg-yellow-500/10 text-yellow-400":
                            "border-green-500/30 bg-green-500/10 text-green-400")}>
                            {v.tier}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <span className={cn("text-sm font-bold", v.score<40?"text-red-400":v.score<70?"text-yellow-400":"text-green-400")}>{v.score}</span>
                        </TableCell>
                        <TableCell>
                          {v.trend==="up"   && <ArrowUp   className="w-4 h-4 text-green-400" />}
                          {v.trend==="down" && <ArrowDown  className="w-4 h-4 text-red-400" />}
                          {v.trend==="flat" && <ArrowRight className="w-4 h-4 text-muted-foreground" />}
                        </TableCell>
                        <TableCell>
                          <Button variant="outline" size="sm" className="h-7 text-xs">Review</Button>
                        </TableCell>
                      </TableRow>
                    )
                  ))}
                </TableBody>
              </Table>
              <div className="p-4 border-t border-border/30">
                <Button variant="ghost" className="w-full text-blue-400 hover:text-blue-300 text-xs" onClick={()=>setView("deep-dive")}>
                  View all {summary.vendors.toLocaleString()} vendors <ChevronRight className="w-3 h-3 ml-1" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Live Intelligence */}
        <div className="col-span-3">
          <Card className="border-border/50 bg-card/60 backdrop-blur h-full">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm flex items-center gap-2">
                  <Radio className="w-4 h-4 text-red-400" /> Live Intelligence
                </CardTitle>
                <Badge variant="outline" className="text-xs text-red-400 border-red-400/30 bg-red-400/10">
                  <span className="w-1.5 h-1.5 rounded-full bg-red-500 mr-1.5 animate-pulse inline-block" />
                  Live
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <ScrollArea className="h-[380px]">
                <div className="p-4 space-y-3">
                  {alerts.slice(0,5).map(alert=>(
                    <motion.div key={alert.id} initial={{opacity:0,x:20}} animate={{opacity:1,x:0}}
                      className={cn("pl-3 border-l-2",
                        alert.severity==="critical"?"border-red-500 bg-red-500/5":
                        alert.severity==="high"?"border-yellow-500 bg-yellow-500/5":
                        "border-blue-500 bg-blue-500/5","rounded-r-lg p-2.5")}>
                      <p className={cn("text-xs font-bold uppercase tracking-wider",
                        alert.severity==="critical"?"text-red-400":alert.severity==="high"?"text-yellow-400":"text-blue-400")}>
                        {alert.source} · {alert.time}
                      </p>
                      <p className="text-xs text-foreground/90 mt-1 leading-relaxed">{alert.title} for <span className="font-semibold">{alert.vendor}</span></p>
                    </motion.div>
                  ))}
                </div>
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

// ─── VendorDeepDive ───────────────────────────────────────────────────────────

function VendorDeepDive({ vendor, alerts, mode, setView }: { vendor: Vendor; alerts: Alert[]; mode: string; setView: (v: View) => void }) {
  const sevColor = vendor.score < 40 ? "text-red-400" : vendor.score < 70 ? "text-yellow-400" : "text-green-400";
  return (
    <div className="space-y-6">
      <div>
        <Badge variant="outline" className="text-blue-400 border-blue-400/30 bg-blue-400/10 mb-3">Vendor Deep-Dive</Badge>
        <h1 className="text-3xl font-bold tracking-tight">Vendor Profile</h1>
        <p className="text-muted-foreground mt-1">Detailed risk assessment and compliance status for {vendor.name}</p>
      </div>

      {/* Hero */}
      <Card className="border-border/50 bg-gradient-to-br from-card to-card/40 relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-blue-500/50 to-transparent" />
        <CardContent className="p-6">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-4xl font-black tracking-tight">{vendor.name}</h2>
              <p className="text-muted-foreground mt-1 text-sm">Aerospace &amp; Defense · Tier 1 Critical</p>
              <div className="flex gap-4 mt-4">
                {[
                  {label:"Active Contracts",value:"4"},
                  {label:"Annual Spend",value:"$1.2B"},
                  {label:"Open Incidents",value:"14",red:true},
                  {label:"Last Audit",value:"Oct 24"},
                ].map(({label,value,red})=>(
                  <div key={label} className="pl-3 border-l-2 border-yellow-500/60">
                    <p className={cn("text-xl font-bold",red?"text-red-400":"text-foreground")}>{value}</p>
                    <p className="text-xs text-muted-foreground">{label}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="text-right">
              <p className={cn("text-6xl font-black tabular-nums",sevColor)}>{vendor.score}</p>
              <p className="text-xs text-muted-foreground mt-1">/ 100 Garuda Risk Score</p>
              <Progress value={vendor.score} className="w-32 h-2 mt-2 ml-auto" />
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-12 gap-6">
        {/* Risk dims */}
        <div className="col-span-4">
          <Card className="border-border/50 bg-card/60 backdrop-blur">
            <CardHeader className="pb-2"><CardTitle className="text-sm">Risk Dimensions</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              {RISK_DIMS.map(([label,value])=>(
                <div key={label} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="font-medium">{label}</span>
                    <span className="text-muted-foreground">{value}%</span>
                  </div>
                  <Progress value={Number(value)} className={cn("h-2",Number(value)>70?"[&>div]:bg-red-500":Number(value)>50?"[&>div]:bg-yellow-500":"[&>div]:bg-green-500")} />
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* SLA trend */}
        <div className="col-span-4">
          <Card className="border-border/50 bg-card/60 backdrop-blur h-full">
            <CardHeader className="pb-2"><CardTitle className="text-sm">SLA vs Risk Trend</CardTitle></CardHeader>
            <CardContent>
              <div className="flex items-end justify-center gap-4 h-36">
                {[{h:42,hot:false},{h:57,hot:false},{h:48,hot:false},{h:68,hot:true}].map(({h,hot},i)=>(
                  <motion.div key={i} initial={{scaleY:0}} animate={{scaleY:1}} transition={{delay:i*0.1,duration:0.4,ease:"easeOut"}}
                    className={cn("w-10 rounded-t-md origin-bottom transition-colors",hot?"bg-red-500 shadow-lg shadow-red-500/30":"bg-muted")}
                    style={{height:`${h}%`}} />
                ))}
              </div>
              <div className="flex justify-center gap-4 mt-3">
                {["Q1","Q2","Q3","Q4"].map(q=><span key={q} className="text-xs text-muted-foreground">{q}</span>)}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Intel */}
        <div className="col-span-4">
          <Card className="border-border/50 bg-card/60 backdrop-blur h-full">
            <CardHeader className="pb-2"><CardTitle className="text-sm flex items-center gap-2"><Radio className="w-4 h-4 text-red-400"/>Live Intelligence</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              {alerts.filter(a=>a.vendor===vendor.name||a.vendor==="CloudServe").slice(0,3).map(a=>(
                <div key={a.id} className="pl-3 border-l-2 border-red-500 bg-red-500/5 rounded-r-lg p-2">
                  <p className="text-xs font-bold text-red-400">{a.source} · {a.time}</p>
                  <p className="text-xs text-foreground/80 mt-0.5">{a.title}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* Compliance artifacts */}
        <div className="col-span-12">
          <Card className="border-border/50 bg-card/60 backdrop-blur">
            <CardHeader className="pb-2"><CardTitle className="text-sm">Compliance Artifacts</CardTitle></CardHeader>
            <CardContent>
              <div className="grid grid-cols-4 gap-3">
                {[
                  {label:"SOC 2 Type II",status:"Valid",    color:"text-green-400",bg:"bg-green-500/10 border-green-500/20"},
                  {label:"ISO 27001",   status:"Expired",  color:"text-red-400",  bg:"bg-red-500/10 border-red-500/20"},
                  {label:"DPDPA",       status:"Valid",    color:"text-green-400",bg:"bg-green-500/10 border-green-500/20"},
                  {label:"Upload",      status:"Add file", color:"text-blue-400", bg:"bg-blue-500/10 border-blue-500/20 border-dashed"},
                ].map(({label,status,color,bg})=>(
                  <button key={label} className={cn("rounded-xl border p-4 text-left transition-all hover:-translate-y-0.5",bg)}>
                    <p className="text-sm font-semibold text-foreground">{label}</p>
                    <p className={cn("text-xs mt-1",color)}>{status}</p>
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="flex justify-end">
        <Button className="bg-blue-600 hover:bg-blue-700 gap-2" onClick={()=>setView("incidents")}>
          Open Incident Response <ChevronRight className="w-4 h-4" />
        </Button>
      </div>
    </div>
  );
}

// ─── IncidentCenter ───────────────────────────────────────────────────────────

function IncidentCenter({ alerts }: { alerts: Alert[] }) {
  const [broadcastText, setBroadcastText] = useState("");
  const [sent, setSent] = useState(false);

  const handleSend = () => { if (!broadcastText.trim()) return; setSent(true); setTimeout(()=>setSent(false), 3000); setBroadcastText(""); };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <Badge variant="outline" className="text-orange-400 border-orange-400/30 bg-orange-400/10 mb-3">Active Crisis Mode</Badge>
          <h1 className="text-3xl font-bold tracking-tight">Incident &amp; Mitigation</h1>
          <p className="text-muted-foreground mt-1">Triage, mitigate, and broadcast across active vendor incidents</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" className="gap-2"><Download className="w-4 h-4"/>Export Log</Button>
          <Button size="sm" className="gap-2 bg-yellow-500 hover:bg-yellow-600 text-black font-semibold"><Bell className="w-4 h-4"/>Acknowledge All</Button>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Alerts list */}
        <div className="col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-red-400"/>Active Alerts</h3>
            <Badge className="bg-foreground/10 text-foreground text-xs">{alerts.length}</Badge>
          </div>
          {alerts.slice(0,4).map((alert,i)=>(
            <motion.div key={alert.id} initial={{opacity:0,x:-20}} animate={{opacity:1,x:0}} transition={{delay:i*0.08}}>
              <Card className={cn("border-l-4 bg-card/60 backdrop-blur",
                alert.severity==="critical"?"border-l-red-500":alert.severity==="high"?"border-l-yellow-500":"border-l-blue-500")}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <Badge variant="outline" className={cn("text-xs",
                          alert.severity==="critical"?"border-red-500/30 bg-red-500/10 text-red-400":
                          alert.severity==="high"?"border-yellow-500/30 bg-yellow-500/10 text-yellow-400":
                          "border-blue-500/30 bg-blue-500/10 text-blue-400")}>
                          {alert.severity.toUpperCase()}
                        </Badge>
                        <span className="text-xs text-muted-foreground">{alert.time}</span>
                      </div>
                      <h4 className="text-sm font-semibold mb-1">{alert.title}</h4>
                      <p className="text-xs text-muted-foreground">Detected from {alert.source}. Potential exposure: <span className="text-foreground font-medium">{alert.vendor}</span></p>
                    </div>
                    <div className="flex flex-col items-end gap-2 shrink-0">
                      <Badge variant="outline" className="text-xs capitalize">{alert.status}</Badge>
                      <Button variant="outline" size="sm" className="h-7 text-xs">Details</Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>

        {/* Right column: mitigation + audit */}
        <div className="col-span-5 space-y-4">
          {/* AI Mitigation */}
          <Card className="border-border/50 bg-card/60 backdrop-blur">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center gap-2">
                <Shield className="w-4 h-4 text-blue-400" /> AI Mitigation
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <p className="text-xs text-muted-foreground">Garuda has formulated response strategies. Review and execute.</p>
              <Button className="w-full justify-between bg-yellow-500/10 border border-yellow-500/20 text-yellow-400 hover:bg-yellow-500/20 text-xs h-9" variant="ghost">
                Initiate secondary vendor backup <ChevronRight className="w-3 h-3" />
              </Button>
              <Button className="w-full justify-between bg-blue-500/10 border border-blue-500/20 text-blue-400 hover:bg-blue-500/20 text-xs h-9" variant="ghost">
                Request audit clarification <ChevronRight className="w-3 h-3" />
              </Button>
            </CardContent>
          </Card>

          {/* Broadcast */}
          <Card className="border-border/50 bg-card/60 backdrop-blur">
            <CardHeader className="pb-2"><CardTitle className="text-sm">Broadcast</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              <div className="flex gap-2">
                {["Legal","Security","PR"].map(t=>(
                  <Badge key={t} variant="outline" className="text-xs cursor-pointer hover:bg-accent transition-colors">{t}</Badge>
                ))}
              </div>
              <textarea value={broadcastText} onChange={e=>setBroadcastText(e.target.value)} rows={3}
                className="w-full rounded-lg border border-border/50 bg-background/60 p-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring placeholder:text-muted-foreground"
                placeholder="Draft urgent notification…" />
              <Button className="w-full text-xs h-8" onClick={handleSend} disabled={!broadcastText.trim()}>
                <AnimatePresence mode="wait">
                  {sent ? <motion.span key="sent" initial={{opacity:0}} animate={{opacity:1}}>✓ Sent!</motion.span>
                       : <motion.span key="send" initial={{opacity:0}} animate={{opacity:1}}>Send Notification</motion.span>}
                </AnimatePresence>
              </Button>
            </CardContent>
          </Card>

          {/* Audit Trail */}
          <Card className="border-border/50 bg-card/60 backdrop-blur">
            <CardHeader className="pb-2"><CardTitle className="text-sm">Action Audit Trail</CardTitle></CardHeader>
            <CardContent className="space-y-0">
              {["V-4992 isolated","Backup route opened","Legal team notified","CISO briefed"].map((item,i)=>(
                <div key={item} className={cn("flex items-center justify-between py-2.5 text-xs",i<3?"border-b border-border/30":"")}>
                  <span className="text-foreground/80">{item}</span>
                  <Badge className="text-xs bg-green-500/10 text-green-400 border-green-500/20 border">Logged</Badge>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
