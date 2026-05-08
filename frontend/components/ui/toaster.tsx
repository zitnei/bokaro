"use client";

import * as React from "react";
import * as Toast from "@radix-ui/react-toast";

import { cn } from "@/lib/utils";

interface ToastItem {
  id: number;
  title: string;
  description?: string;
  tone?: "info" | "error" | "success";
}

let pushImpl: ((t: Omit<ToastItem, "id">) => void) | null = null;

export function toast(t: Omit<ToastItem, "id">) {
  if (pushImpl) pushImpl(t);
}

export function Toaster() {
  const [items, setItems] = React.useState<ToastItem[]>([]);
  React.useEffect(() => {
    pushImpl = (t) => setItems((prev) => [...prev, { id: Date.now() + Math.random(), ...t }]);
    return () => {
      pushImpl = null;
    };
  }, []);

  return (
    <Toast.Provider swipeDirection="right" duration={5000}>
      {items.map((it) => (
        <Toast.Root
          key={it.id}
          onOpenChange={(o) => {
            if (!o) setItems((p) => p.filter((x) => x.id !== it.id));
          }}
          className={cn(
            "glass p-4 fixed bottom-6 right-6 w-80 border-l-4",
            it.tone === "error" && "border-accent-red",
            it.tone === "success" && "border-emerald-400",
            (!it.tone || it.tone === "info") && "border-cyan-400"
          )}
        >
          <Toast.Title className="font-semibold text-white">{it.title}</Toast.Title>
          {it.description && (
            <Toast.Description className="text-sm text-white/70 mt-1">
              {it.description}
            </Toast.Description>
          )}
        </Toast.Root>
      ))}
      <Toast.Viewport className="fixed bottom-0 right-0 z-50 m-0 flex w-96 max-w-[100vw] list-none flex-col gap-2 p-6 outline-none" />
    </Toast.Provider>
  );
}
