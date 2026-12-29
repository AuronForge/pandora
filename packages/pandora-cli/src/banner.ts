/**
 * PANDORA by AuronForge — Official CLI Banner & Status Helpers
 * Zero-dependency ANSI truecolor helpers aligned with pandora-tokens.css
 * Ready to drop into packages/pandora-cli
 */

const RESET = "\x1b[0m";
const BOLD = "\x1b[1m";
const DIM = "\x1b[2m";

const rgb = (r: number, g: number, b: number) => `\x1b[38;2;${r};${g};${b}m`;

export const PANDORA_ANSI = {
  petrol: rgb(11, 58, 80),        // #0B3A50
  action: rgb(0, 107, 149),       // #006B95
  cyan: rgb(0, 166, 226),         // #00A6E2
  sky: rgb(113, 209, 246),        // #71D1F6
  ice: rgb(169, 228, 255),        // #A9E4FF
  gold: rgb(255, 196, 0),         // #FFC400 (Pandora Vault Core)
  paper: rgb(245, 246, 248),      // #F5F6F8
  muted: rgb(139, 152, 168),      // #8B98A8
  border: rgb(52, 65, 82),        // #344152
  active: rgb(16, 185, 129),      // #10B981
  draft: rgb(245, 158, 11),       // #F59E0B
  quarantine: rgb(249, 115, 22),  // #F97316
  archived: rgb(100, 114, 134),   // #647286
  blocked: rgb(239, 68, 68),      // #EF4444
} as const;

export type ArtifactKind = "skill" | "agent" | "pack" | "adapter";
export type VaultStatus = "active" | "draft" | "quarantine" | "archived" | "blocked";
export type SyncState = "synced" | "syncing" | "drift" | "unsynced";
export type ScannerSeverity = "low" | "medium" | "high";

export interface PandoraBannerOptions {
  version?: string;
  transport?: "stdio" | "http";
  vaultPath?: string;
  providers?: string[];
  quarantineCount?: number;
}

export function renderPandoraBanner(opts: PandoraBannerOptions = {}): string {
  const {
    version = "0.0.1",
    transport = "stdio",
    vaultPath = "~/.pandora",
    providers = ["claude", "antigravity", "codex", "jarvis", "ultron"],
    quarantineCount = 0,
  } = opts;

  const { action, cyan, sky, gold, paper, muted, border, quarantine } = PANDORA_ANSI;

  // Geometric Pandora Vault mark (Gold Gem + Open Flaps + Isometric Base)
  const markLines = [
    `  ${gold}╱▼╲${RESET}  `,
    `${cyan}╲${sky}╱${action}═${sky}╲${cyan}╱${RESET} `,
    ` ${action}╲▄╱${RESET}  `,
  ];

  const providerSummary = providers.map((p) => `${sky}${p}${RESET}`).join(` ${border}·${RESET} `);
  const quarantineTag =
    quarantineCount > 0
      ? `  ${border}│${RESET}  ${BOLD}${quarantine}▲ ${quarantineCount} em quarentena${RESET}`
      : "";

  const textLines = [
    `${BOLD}${paper}PANDORA${RESET}  ${muted}v${version}${RESET}  ${border}│${RESET}  ${cyan}MCP:${transport}${RESET}  ${border}│${RESET}  ${muted}vault:${RESET} ${paper}${vaultPath}${RESET}${quarantineTag}`,
    `${muted}by AuronForge${RESET}  ${border}│${RESET}  ${DIM}${paper}Crie uma vez. Equipe todas as IAs.${RESET}`,
    `${muted}adapters:${RESET} ${providerSummary}`,
  ];

  const rows = markLines.map((mark, i) => `${mark}  ${textLines[i]}`);
  const rule = `${border}${"─".repeat(74)}${RESET}`;

  return ["", ...rows, rule, ""].join("\n");
}

export function formatVaultStatusBadge(status: VaultStatus): string {
  const { active, draft, quarantine, archived, blocked } = PANDORA_ANSI;

  switch (status) {
    case "active":
      return `${BOLD}${active}◆ active${RESET}`;
    case "draft":
      return `${BOLD}${draft}○ draft${RESET}`;
    case "quarantine":
      return `${BOLD}${quarantine}▲ quarantine${RESET}`;
    case "archived":
      return `${DIM}${archived}◇ archived${RESET}`;
    case "blocked":
      return `${BOLD}${blocked}✕ blocked${RESET}`;
  }
}

export function formatSyncStatusBadge(state: SyncState): string {
  const { active, cyan, draft, archived } = PANDORA_ANSI;

  switch (state) {
    case "synced":
      return `${BOLD}${active}✓ synced${RESET}`;
    case "syncing":
      return `${BOLD}${cyan}↻ syncing${RESET}`;
    case "drift":
      return `${BOLD}${draft}▲ drift${RESET}`;
    case "unsynced":
      return `${DIM}${archived}○ unsynced${RESET}`;
  }
}

export function formatArtifactKindBadge(kind: ArtifactKind): string {
  const { sky, gold, active, ice } = PANDORA_ANSI;

  switch (kind) {
    case "skill":
      return `${sky}[skill]${RESET}`;
    case "agent":
      return `${gold}[agent]${RESET}`;
    case "pack":
      return `${active}[pack]${RESET}`;
    case "adapter":
      return `${ice}[adapter]${RESET}`;
  }
}

export function formatScannerSeverityBadge(severity: ScannerSeverity): string {
  const { sky, draft, blocked } = PANDORA_ANSI;

  switch (severity) {
    case "low":
      return `${sky}[LOW]${RESET}`;
    case "medium":
      return `${BOLD}${draft}[MEDIUM]${RESET}`;
    case "high":
      return `${BOLD}${blocked}[HIGH]${RESET}`;
  }
}
