"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Download, Film, Save, Trash2, Upload, Wand2 } from "lucide-react";

import { AuthGuard } from "@/components/auth-guard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toaster";
import { type Analysis, ApiError, type Project, type RenderJob, api, getToken } from "@/lib/api";

const MOODS = [
  { id: "neon", label: "Neon" },
  { id: "glitch", label: "Glitch" },
  { id: "dream", label: "Dream" },
  { id: "noir", label: "Noir" },
  { id: "wave", label: "Wave" },
];

export default function ProjectPage({ params }: { params: { id: string } }) {
  return (
    <AuthGuard>
      <Editor projectId={Number(params.id)} />
    </AuthGuard>
  );
}

function Editor({ projectId }: { projectId: number }) {
  const router = useRouter();
  const [project, setProject] = useState<Project | null>(null);
  const [job, setJob] = useState<RenderJob | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    api<Project>(`/api/projects/${projectId}`).then(setProject).catch(() => {
      toast({ title: "プロジェクトが見つかりません", tone: "error" });
      router.push("/dashboard");
    });
  }, [projectId, router]);

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  if (!project) {
    return <div className="text-white/50 py-10 text-center">読み込み中...</div>;
  }

  const update = (patch: Partial<Project>) => setProject({ ...project, ...patch });

  async function save() {
    setBusy(true);
    try {
      const p = await api<Project>(`/api/projects/${projectId}`, {
        method: "PUT",
        json: {
          title: project!.title,
          mood: project!.mood,
          lyrics: project!.lyrics,
          description: project!.description,
        },
      });
      setProject(p);
      toast({ title: "保存しました", tone: "success" });
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : "save failed";
      toast({ title: "保存失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  async function uploadAudio(file: File) {
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const p = await api<Project>(`/api/projects/${projectId}/audio`, {
        method: "POST",
        formData: form,
      });
      setProject(p);
      toast({ title: "音源アップロード成功", tone: "success" });
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : "upload failed";
      toast({ title: "アップロード失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  async function runAnalysis() {
    setBusy(true);
    try {
      const a = await api<Analysis>("/api/analysis", {
        method: "POST",
        json: { project_id: projectId },
      });
      setAnalysis(a);
      if (a.suggested_mood && project) update({ mood: a.suggested_mood });
      toast({ title: "解析完了", description: `BPM ${a.bpm} / mood ${a.suggested_mood}`, tone: "success" });
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : "analysis failed";
      toast({ title: "解析失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  function startPolling(jobId: number) {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const j = await api<RenderJob>(`/api/render/${jobId}`);
        setJob(j);
        if (j.status === "success" || j.status === "failed" || j.status === "canceled") {
          if (pollRef.current) clearInterval(pollRef.current);
          if (j.status === "success") toast({ title: "MV生成完了", tone: "success" });
          if (j.status === "failed") toast({ title: "生成失敗", description: j.error || "", tone: "error" });
        }
      } catch {
        /* keep trying */
      }
    }, 1500);
  }

  async function startRender() {
    setBusy(true);
    try {
      const j = await api<RenderJob>("/api/render", {
        method: "POST",
        json: { project_id: projectId, preset: project!.mood },
      });
      setJob(j);
      toast({ title: "MV生成キューに追加" });
      startPolling(j.id);
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : "render failed";
      toast({ title: "生成失敗", description: msg, tone: "error" });
    } finally {
      setBusy(false);
    }
  }

  async function destroy() {
    if (!confirm("プロジェクトを削除しますか?")) return;
    try {
      await api(`/api/projects/${projectId}`, { method: "DELETE" });
      toast({ title: "削除しました" });
      router.push("/dashboard");
    } catch {
      toast({ title: "削除失敗", tone: "error" });
    }
  }

  const downloadHref = job?.download_url
    ? `${job.download_url}${job.download_url.includes("?") ? "&" : "?"}token=${encodeURIComponent(getToken() || "")}`
    : null;

  return (
    <div className="grid lg:grid-cols-[1fr_360px] gap-8">
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold">{project.title || "Untitled"}</h1>
          <div className="flex gap-2">
            <Button onClick={save} variant="secondary" disabled={busy}>
              <Save className="h-4 w-4" /> 保存
            </Button>
            <Button onClick={destroy} variant="danger" size="sm">
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">プロジェクト情報</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>タイトル</Label>
              <Input value={project.title} onChange={(e) => update({ title: e.target.value })} />
            </div>

            <div className="space-y-2">
              <Label>雰囲気 (mood)</Label>
              <div className="flex flex-wrap gap-2">
                {MOODS.map((m) => (
                  <button
                    key={m.id}
                    onClick={() => update({ mood: m.id })}
                    className={`px-3 h-8 rounded-md text-sm transition border ${
                      project.mood === m.id
                        ? "border-cyan-400 bg-cyan-500/10 text-cyan-200"
                        : "border-white/10 text-white/70 hover:border-white/30"
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Label>説明</Label>
              <Input
                value={project.description}
                onChange={(e) => update({ description: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label>歌詞</Label>
              <Textarea
                value={project.lyrics}
                onChange={(e) => update({ lyrics: e.target.value })}
                rows={10}
                placeholder="1行ずつテロップとして表示されます"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">音源</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {project.audio_path ? (
              <p className="text-sm text-white/60">
                アップロード済み:{" "}
                <span className="text-cyan-300 font-mono text-xs">
                  {project.audio_path.split(/[\\/]/).pop()}
                </span>
              </p>
            ) : (
              <p className="text-sm text-white/50">まだアップロードされていません</p>
            )}
            <div className="flex gap-2">
              <input
                ref={fileInput}
                type="file"
                accept="audio/*"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) uploadAudio(f);
                }}
              />
              <Button onClick={() => fileInput.current?.click()} variant="secondary" disabled={busy}>
                <Upload className="h-4 w-4" /> 音源をアップロード
              </Button>
              <Button onClick={runAnalysis} variant="outline" disabled={busy || !project.audio_path}>
                <Wand2 className="h-4 w-4" /> AI解析
              </Button>
            </div>
            {analysis && (
              <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
                <Stat label="BPM" v={analysis.bpm?.toFixed(1)} />
                <Stat label="KEY" v={analysis.key} />
                <Stat label="MOOD" v={analysis.suggested_mood} />
                <Stat label="ENERGY" v={analysis.energy?.toFixed(2)} />
                <Stat label="VALENCE" v={analysis.valence?.toFixed(2)} />
                <Stat label="DANCE" v={analysis.danceability?.toFixed(2)} />
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Film className="h-4 w-4" /> プレビュー (1080×1920)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="mx-auto w-[200px] h-[356px] rounded-2xl border border-white/10 bg-gradient-to-b from-cyan-500/10 to-accent-red/10 overflow-hidden grid-bg scanline relative">
              <div className="absolute inset-0 grid place-items-center text-center px-3">
                <div>
                  <div className="text-[10px] uppercase tracking-widest text-cyan-300/80">
                    {project.mood}
                  </div>
                  <div className="mt-1 text-sm font-semibold glow-text line-clamp-3">
                    {(project.lyrics?.split("\n").find(Boolean) || project.title || "VocaMV") as string}
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">レンダリング</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {job && (
              <div className="space-y-2">
                <div className="flex justify-between text-xs">
                  <span className="text-white/60">Status</span>
                  <Badge
                    tone={
                      job.status === "success"
                        ? "success"
                        : job.status === "failed"
                          ? "red"
                          : job.status === "running"
                            ? "warn"
                            : "cyan"
                    }
                  >
                    {job.status}
                  </Badge>
                </div>
                <Progress value={job.progress} />
                <div className="text-xs text-white/50">{job.progress}%</div>
                {job.error && <p className="text-xs text-accent-red">{job.error}</p>}
              </div>
            )}

            <Button
              onClick={startRender}
              disabled={busy || !project.audio_path || job?.status === "running"}
              className="w-full"
            >
              <Wand2 className="h-4 w-4" /> MV生成スタート
            </Button>

            {downloadHref && (
              <Button asChild variant="outline" className="w-full">
                <a href={downloadHref} target="_blank" rel="noreferrer">
                  <Download className="h-4 w-4" /> MP4をダウンロード
                </a>
              </Button>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function Stat({ label, v }: { label: string; v: string | number | null | undefined }) {
  return (
    <div className="rounded-md bg-white/5 px-2 py-2 text-center">
      <div className="text-[10px] text-white/50 uppercase tracking-wider">{label}</div>
      <div className="text-sm font-mono">{v ?? "--"}</div>
    </div>
  );
}
