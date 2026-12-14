// The top bar's Export. It runs the open Workspace's own export (the handle Workspace fills), so the two buttons
// cannot drift apart. createElement instead of JSX so node's test runner can import it.
import { createElement, type RefObject } from "react";

export type ExportRef = RefObject<(() => Promise<void>) | null>;

export function TopExport({ exporter, ready }: { exporter: ExportRef; ready: boolean }) {
  return createElement(
    "button",
    { className: "btn", disabled: !ready, onClick: () => void exporter.current?.(), title: "Save the fields as a CSV and the deadlines as a calendar file" },
    "Export",
  );
}
