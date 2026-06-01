"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Database, Loader2, PlugZap, X, XCircle } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { testConnection } from "@/lib/api";
import { useT } from "@/lib/i18n";
import type { ConnectionSettings } from "@/lib/types";
import { cn } from "@/lib/utils";

const STORAGE_KEY = "db_connection_settings";

type Props = {
  isOpen: boolean;
  onClose: () => void;
  onConnected: (settings: ConnectionSettings) => void;
  activeConnection: ConnectionSettings | null;
};

const defaultSettings: ConnectionSettings = {
  server: "",
  database: "",
  username: "",
  password: "",
  windows_auth: false,
  port: 1433,
  timeout: 8,
};

export function DbConnectionModal({ isOpen, onClose, onConnected, activeConnection }: Props) {
  const t = useT();
  const [settings, setSettings] = useState<ConnectionSettings>(defaultSettings);
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string; version?: string | null } | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored) as ConnectionSettings;
        setSettings({ ...defaultSettings, ...parsed, password: "" });
      }
    } catch {}
  }, [isOpen]);

  function set(key: keyof ConnectionSettings, value: unknown) {
    setSettings((prev) => ({ ...prev, [key]: value }));
    setTestResult(null);
  }

  async function handleTest() {
    setIsTesting(true);
    setTestResult(null);
    try {
      const result = await testConnection(settings);
      setTestResult({ success: result.success, message: result.message, version: result.server_version });
      if (result.success) {
        const toStore = { ...settings, password: "" };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(toStore));
      }
    } catch (err) {
      setTestResult({ success: false, message: err instanceof Error ? err.message : "Bağlantı başarısız." });
    } finally {
      setIsTesting(false);
    }
  }

  function handleConnect() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...settings, password: "" }));
    onConnected(settings);
    onClose();
  }

  function handleDisconnect() {
    onConnected(null as unknown as ConnectionSettings);
    onClose();
  }

  if (!isOpen) return null;

  const canConnect = settings.server.trim() && settings.database.trim() &&
    (settings.windows_auth || (settings.username?.trim() && settings.password?.trim()));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <Card
        className="relative w-full max-w-md bg-card shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-sky-300" />
            <span className="font-semibold">SQL Server Bağlantısı</span>
          </div>
          <button type="button" onClick={onClose} className="text-muted-foreground hover:text-foreground">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-4 px-5 py-4">
          <div className="grid grid-cols-[1fr_auto] gap-2">
            <div>
              <label className="mb-1.5 block text-xs text-muted-foreground">Sunucu</label>
              <Input
                placeholder="localhost veya 192.168.1.10"
                value={settings.server}
                onChange={(e) => set("server", e.target.value)}
              />
            </div>
            <div className="w-24">
              <label className="mb-1.5 block text-xs text-muted-foreground">Port</label>
              <Input
                type="number"
                value={settings.port}
                onChange={(e) => set("port", Number(e.target.value))}
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs text-muted-foreground">Veritabanı</label>
            <Input
              placeholder="MyDatabase"
              value={settings.database}
              onChange={(e) => set("database", e.target.value)}
            />
          </div>

          <label className="flex cursor-pointer items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="h-4 w-4 accent-sky-400"
              checked={settings.windows_auth}
              onChange={(e) => set("windows_auth", e.target.checked)}
            />
            Windows Authentication
          </label>

          {!settings.windows_auth && (
            <div className="grid gap-3">
              <div>
                <label className="mb-1.5 block text-xs text-muted-foreground">Kullanıcı Adı</label>
                <Input
                  placeholder="sa"
                  value={settings.username ?? ""}
                  onChange={(e) => set("username", e.target.value)}
                  autoComplete="username"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs text-muted-foreground">Şifre</label>
                <Input
                  type="password"
                  placeholder="••••••••"
                  value={settings.password ?? ""}
                  onChange={(e) => set("password", e.target.value)}
                  autoComplete="current-password"
                />
              </div>
            </div>
          )}

          {testResult && (
            <div
              className={cn(
                "flex items-start gap-2 rounded-md border p-3 text-sm",
                testResult.success
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-100"
                  : "border-red-500/30 bg-red-500/10 text-red-100",
              )}
            >
              {testResult.success ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              ) : (
                <XCircle className="mt-0.5 h-4 w-4 shrink-0" />
              )}
              <div>
                <p>{testResult.message}</p>
                {testResult.version && (
                  <p className="mt-1 text-xs opacity-70">{testResult.version}</p>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between gap-2 border-t border-border px-5 py-4">
          {activeConnection ? (
            <Button type="button" variant="ghost" size="sm" onClick={handleDisconnect} className="text-muted-foreground">
              Bağlantıyı Kes
            </Button>
          ) : (
            <div />
          )}
          <div className="flex gap-2">
            <Button type="button" variant="outline" size="sm" onClick={handleTest} disabled={!canConnect || isTesting}>
              {isTesting ? <Loader2 className="h-4 w-4 animate-spin" /> : <PlugZap className="h-4 w-4" />}
              Test Et
            </Button>
            <Button
              type="button"
              size="sm"
              onClick={handleConnect}
              disabled={!canConnect || !testResult?.success}
            >
              <Database className="h-4 w-4" />
              Bağlan
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
