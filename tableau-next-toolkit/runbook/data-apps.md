# Tableau Next Data Apps

How Tableau Next Data Apps work with a Salesforce org, how they are authored and published, what permissions and
org settings they require, and the known runtime gotchas (verified Dec 2026 from live Data Apps MCP skills/tools
and official help docs).

> **Status (Dec 2026):** Rolling out / pilot on Tableau Next. Not every Tableau Next org has Data Apps enabled yet
> — check whether the authoring MCP server exposes `create_data_app` / `publish_data_app` before promising a build.

---

## 1. What a Tableau Next Data App is

A Tableau Next Data App is a **custom React + TypeScript analytics application** hosted inside Salesforce and
authored through an AI/MCP client (Cursor, Claude, etc.) rather than a local LWC/SFDX project or the classic
drag-and-drop dashboard editor:

- **Server-side numbered draft revisions:** There is no local repo, local dev server, or local build toolchain.
  Drafts live on the server as numbered revisions modified via Data Apps Connect API / MCP tools.
- **Standard file shape:**
  - `index.html`
  - `src/app.tsx` (mounts `AppSdkProvider` with `src/app.spec.json`)
  - `src/app.spec.json` (data layer: registered queries, filters, and parameters)
  - `src/pages/<Component>.tsx` (page composition; custom components must live in `src/components/`)
  - `src/styles/global.css`
- **Platform runtime and approved packages:**
  - App code imports `@analytics/data-app-sdk`, `src/lib/sdk/data-app-sdk-react`, and `@analytics/data-app-ui-kit/...`,
    which the server links at build time (nothing to install).
  - Additional third-party libraries are restricted to a security-reviewed catalog pinned via `add_data_app_package`
    (listed by `list_data_app_packages`). As of Dec 2026: `echarts` (`5.5.1`), `@tanstack/react-table` (`8.21.3`),
    `date-fns` (`4.1.0`), and `@analytics/visualization` (Monarch). Unlisted packages are refused.
- **Built-in Data and Advanced views:** The SDK automatically mounts an Advanced view (`⌥⇧D`) showing the app's
  spec and source code (comments included) to end users, so keep code comments business-readable.

---

## 2. Supported data sources (six query kinds)

Queries are registered in `src/app.spec.json` and validated against live org data with `check_data_app_queries`:

| Kind | Source | Notes |
|---|---|---|
| `semantic` | Tableau Next Semantic Data Model (SDM) | Governed dimensions, measures, relationships, filters |
| `metric` | Tableau Next Metric | Pre-defined KPIs on an SDM |
| `sobject` | Core Salesforce SObject | Discover with `list_sobjects` / `describe_sobject` |
| `sql` | Data 360 object (DMO / DLO) | Direct Data Cloud SQL |
| `static` | Inline static data | Small reference datasets |
| `csv` | User-supplied CSV | Hard limit **1024 KB** UTF-8; larger CSVs must become an SDM |

---

## 3. Authoring and publish lifecycle

| Step | MCP tool | Connect API operation | Notes |
|---|---|---|---|
| Read authoring skills first | `list_data_app_skills` → `get_data_app_skill` / `get_data_app_skill_file` | `getDataAppSkill`, `getDataAppSkillFile` | Always read `app-shape`, `data-app-data-system`, `data-app-visual-system`, `data-app-workflow` (and `app-update` for existing apps) |
| Create starter draft (rev 1) | `create_data_app` | `createDataAppDraft` | `name` (valid `DeveloperName`, ≤40 chars), `label`, `sdm`, business `description` (naming the framework fails build) |
| Edit files (new revision) | `edit_data_app` | `updateDataAppDraft` | Pass `baseRevision` and `write_file` / `edit_file` / `delete_file` ops; recover from `STALE_REVISION` by re-reading |
| Read draft files | `read_data_app_file` | `getDataAppDraft` | Lists files when `path` is omitted |
| Pin an approved library | `add_data_app_package` | `addDataAppDraftPackage` | Only packages returned by `list_data_app_packages` |
| Live preview & data check | `preview_data_app`, `check_data_app_queries`, `get_data_app_check` | — | Verifies every registered query returns rows and checks fanout/render errors |
| Pre-publish build check | `validate_data_app` | — | Runs server-side compile and static checks without deploying |
| Choose destination workspace | `list_workspaces` | `getWorkspaces` | Required before first publish (`analyticsWorkspaceId`) |
| Publish to org | `publish_data_app` → `get_data_app_deploy_status` | `publishDataAppDraft` | Async org-side build & upload; poll until `succeeded` (returns app URL) or `failed` |
| Edit an already published app | `open_data_app` | — | Opens live app as a new draft revision; republish updates it in place |

### What publishing creates in the org

- Publish is an **upload to Salesforce Pages**, *not* a Salesforce Metadata API deploy (no `CustomApplication`, no
  App Launcher tile, no PermissionSet or assignment deployed).
- Live URL: `https://<my-domain>.lightning.force.com/tableau/dataApp/<appName>`.
- Stored in the chosen Tableau Next Workspace as an **`AnalyticsDashboard`** record; **Unified Catalog**
  automatically extracts its lineage (`SDM → Data App`, `DMO/DLO/CIO → Data App`).
- Server-side build checks (`build`, `unsupported code`, `browser capabilities`, `styles`) are hard gates: any
  finding blocks publish with file and line numbers.

---

## 4. Org prerequisites, permissions and security

- **Feature enablement:** Tableau Next Data Apps must be enabled on the org, and the MCP client must connect to an
  authoring-enabled Tableau Next / Headless360 MCP server (read-only Tableau Next MCP servers do not expose
  `*_data_app` tools).
- **Author permissions:**
  - **Tableau Next Creator** permission set license (included with Tableau Next Analyst / Admin)
  - User permissions for creating/editing Tableau Data Apps and deploying UI bundles
  - Edit access on the target Tableau Next Workspace
- **Viewer runtime and security:**
  - **Runs as the viewer:** Queries execute in the logged-in viewer's context, so Data 360 row-level security (RLS)
    and org/SDM permissions are enforced automatically.
  - **`API Enabled` required for viewers (Dec 2026):** Viewers without `API Enabled` can open the page shell, but
    semantic-model queries fail with HTTP `403 API_DISABLED_FOR_ORG`. Factor this into rollouts for restricted or
    external user profiles.
  - **Strict CSP / Allowed Origins:** External domains, scripts, and external redirect links are blocked unless
    whitelisted in the org's Allowed Origins settings.
- **Tableau Cloud vs. Tableau Next:** As of Dec 2026, there is **no supported migration path** between Tableau
  Cloud Data Apps (`.twbx` + Extensions API) and Tableau Next Data Apps (`@analytics/data-app-sdk` + Salesforce
  Pages). Treat them as separate targets with different data/API layers.

---

## 5. Conflicting guidance

None yet (first documented Dec 2026). Re-verify pilot enablement, `API Enabled` viewer requirement, and
Cloud-to-Next parity once Data Apps reaches GA.
