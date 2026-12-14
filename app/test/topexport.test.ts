// Run: npm test. The top bar's Export is enabled and runs the export the open Workspace put in the handle.
import assert from "node:assert/strict";
import { test } from "node:test";
import { TopExport } from "../src/TopExport.ts";

test("top-bar Export is enabled and calls the Workspace's export", () => {
  let calls = 0;
  const exporter: { current: (() => Promise<void>) | null } = { current: null };
  const button = TopExport({ exporter, ready: true }) as { props: { disabled: boolean; onClick: () => void } };
  assert.equal(button.props.disabled, false);
  exporter.current = async () => void calls++; // filled after the button renders, as in the app
  button.props.onClick();
  assert.equal(calls, 1);
});
