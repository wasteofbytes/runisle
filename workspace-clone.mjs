import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";

const workspace = "/workspace";
const repo = workspace + "/repo";
const store = workspace + "/.git-credential";
const helper = '!f() { if [ "$1" = get ]; then git credential-store --file=/workspace/.git-credential get; fi; }; f';
const settings = ["-c", "credential.helper=", "-c", "credential.helper=" + helper,
  "-c", "credential.useHttpPath=true"];
const env = { ...process.env, GIT_TERMINAL_PROMPT: "0" };

function git(args, input) {
  const result = spawnSync("git", args, { input, env, stdio: ["pipe", "ignore", "ignore"] });
  if (result.status !== 0) throw new Error("Git operation failed.");
}

try {
  process.umask(0o077);
  const url = new URL(readFileSync(0, "utf8").trim());
  if (url.protocol !== "https:" || url.search || url.hash || url.pathname === "/") {
    throw new Error("Invalid repository URL.");
  }
  if (url.username || url.password) {
    // When only a token is supplied, use GitHub's HTTPS username convention.
    if (!url.password) {
      url.password = url.username;
      url.username = "x-access-token";
    }
    writeFileSync(store, url.href + "\n", { mode: 0o600, flag: "wx" });
  }
  url.username = "";
  url.password = "";
  git([...settings, "clone", "--", url.href, repo]);
  git(["-C", repo, "config", "--local", "--add", "credential.helper", ""]);
  git(["-C", repo, "config", "--local", "--add", "credential.helper", helper]);
  git(["-C", repo, "config", "--local", "credential.useHttpPath", "true"]);
  writeFileSync(workspace + "/.ready", "", { flag: "wx" });
} catch {
  console.error("runisle: clone failed. Check the HTTPS URL, network, and Git credential.");
  process.exitCode = 1;
}
