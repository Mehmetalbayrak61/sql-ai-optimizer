"use client";

import dynamic from "next/dynamic";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full min-h-[420px] items-center justify-center rounded-md border border-border bg-[#0b0f17] text-sm text-muted-foreground">
      Initializing SQL editor...
    </div>
  ),
});

type SqlEditorProps = {
  value: string;
  onChange: (value: string) => void;
};

export function SqlEditor({ value, onChange }: SqlEditorProps) {
  return (
    <div className="h-[460px] overflow-hidden rounded-md border border-border bg-[#0b0f17] lg:h-[640px]">
      <MonacoEditor
        height="100%"
        defaultLanguage="sql"
        language="sql"
        theme="vs-dark"
        value={value}
        onChange={(nextValue) => onChange(nextValue ?? "")}
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          fontFamily: "var(--font-mono)",
          lineHeight: 22,
          scrollBeyondLastLine: false,
          smoothScrolling: true,
          padding: { top: 18, bottom: 18 },
          wordWrap: "on",
          tabSize: 2,
          automaticLayout: true,
          cursorBlinking: "smooth",
          renderLineHighlight: "all",
        }}
      />
    </div>
  );
}
