// Ready Repo: in-browser AGENTS.md generator for public GitHub repos.
// Reads the repo's file tree, package files and CI workflows through the public
// GitHub API and raw.githubusercontent.com. Nothing is sent anywhere else.
(function () {
  "use strict";
  var TAILORED = "https://buy.stripe.com/9B68wQ7Bi9E9dUY0kX7wA0j";
  var $ = function (id) { return document.getElementById(id); };
  var form = $("gen-form"), input = $("repo"), status = $("status"), out = $("out"),
      md = $("md"), claude = $("claudemd"), summary = $("summary"), buy = $("buy-tailored");

  function parse(u) {
    u = (u || "").trim().replace(/\.git$/, "").replace(/\/+$/, "");
    var m = u.match(/^(?:https?:\/\/)?(?:www\.)?github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)(?:\/tree\/([^?#]+))?/i) ||
            u.match(/^([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)$/);
    return m ? { owner: m[1], repo: m[2], ref: m[3] || null } : null;
  }
  function say(t, bad) { status.textContent = t; status.className = bad ? "status bad" : "status"; }
  function j(url) {
    return fetch(url, { headers: { Accept: "application/vnd.github+json" } }).then(function (r) {
      if (r.status === 404) throw new Error("Repo not found. It must be public (we only read public repos).");
      if (r.status === 403 || r.status === 429) throw new Error("GitHub's hourly limit for anonymous lookups was reached from your network. Try again in a few minutes.");
      if (!r.ok) throw new Error("GitHub returned " + r.status + ".");
      return r.json();
    });
  }
  function raw(o, path) {
    return fetch("https://raw.githubusercontent.com/" + o.owner + "/" + o.repo + "/" + encodeURIComponent(o.ref).replace(/%2F/g, "/") + "/" + path.split("/").map(encodeURIComponent).join("/"))
      .then(function (r) { return r.ok ? r.text() : ""; }).catch(function () { return ""; });
  }

  // Pull shell commands out of GitHub Actions workflow YAML (single and block `run:` steps).
  function ciCommands(yml) {
    var cmds = [], lines = yml.split(/\r?\n/);
    for (var i = 0; i < lines.length; i++) {
      var m = lines[i].match(/^(\s*)-?\s*run:\s*(.*)$/);
      if (!m) continue;
      var v = m[2].trim();
      if (v === "|" || v === ">" || v === "|-" || v === ">-") {
        var ind = null;
        for (i = i + 1; i < lines.length; i++) {
          var l = lines[i];
          if (!l.trim()) continue;
          var w = l.match(/^\s*/)[0].length;
          if (ind === null) ind = w;
          if (w < ind) { i--; break; }
          cmds.push(l.trim());
        }
      } else if (v) cmds.push(v.replace(/^["']|["']$/g, ""));
    }
    return cmds;
  }
  var CHECK = /\b(test|tests|pytest|tox|nox|lint|ruff|flake8|black|mypy|pyright|eslint|prettier|tsc|typecheck|type-check|vet|clippy|fmt|format|check|build|rspec|rubocop|phpunit|golangci)\b/i;

  var DIRS = {
    src: "source code", lib: "library code", app: "application code", apps: "deployable apps (monorepo)",
    packages: "shared packages (monorepo)", tests: "tests", test: "tests", spec: "tests (RSpec)", docs: "documentation",
    scripts: "helper scripts", examples: "usage examples", cmd: "Go entry points (one folder per binary)",
    internal: "private Go packages", pkg: "public Go packages", components: "UI components", public: "static assets served as-is",
    migrations: "database migrations (ask before editing)", config: "configuration", bin: "executables and scripts",
    benches: "benchmarks", benchmarks: "benchmarks", crates: "Rust workspace crates", tools: "developer tooling",
    e2e: "end-to-end tests", website: "documentation website", site: "website", api: "API code", server: "server code",
    client: "client code", web: "web front end", assets: "static assets", fixtures: "test fixtures", db: "database schema and seeds"
  };
  var GEN = ["dist", "build", ".next", "target", "out", "coverage", "vendor", "node_modules", "__pycache__", ".venv", "venv", "site-packages", "_build", ".turbo"];

  function generate(o, meta, tree, files) {
    var paths = tree.map(function (t) { return t.path; });
    var has = function (p) { return paths.indexOf(p) !== -1; };
    var top = {};
    tree.forEach(function (t) { var s = t.path.split("/"); if (s.length > 1 || t.type === "tree") top[s[0]] = true; });
    var stack = [], cmds = [], notes = [], gotchas = [];
    var add = function (label, c) { if (c && !cmds.some(function (x) { return x[1] === c; })) cmds.push([label, c]); };

    var pj = null;
    if (files["package.json"]) { try { pj = JSON.parse(files["package.json"]); } catch (e) { pj = null; } }
    if (pj) {
      var sc = pj.scripts || {}, deps = Object.assign({}, pj.dependencies || {}, pj.devDependencies || {});
      var pm = has("pnpm-lock.yaml") ? "pnpm" : has("yarn.lock") ? "yarn" : (has("bun.lockb") || has("bun.lock")) ? "bun" : "npm";
      if (pj.packageManager) { var pmm = String(pj.packageManager).split("@")[0]; if (/^(pnpm|yarn|npm|bun)$/.test(pmm)) pm = pmm; }
      var run = { npm: "npm run", pnpm: "pnpm", yarn: "yarn", bun: "bun run" }[pm];
      var x = { npm: "npx", pnpm: "pnpm exec", yarn: "yarn", bun: "bunx" }[pm];
      add("Install", { npm: has("package-lock.json") ? "npm ci" : "npm install", pnpm: "pnpm install --frozen-lockfile", yarn: "yarn install --frozen-lockfile", bun: "bun install" }[pm]);
      stack.push(deps.next ? "Next.js" : deps.nuxt ? "Nuxt" : deps["@sveltejs/kit"] ? "SvelteKit" : deps.astro ? "Astro" : deps.react ? "React" : deps.vue ? "Vue" : deps.express || deps.fastify || deps.hono ? "Node.js server" : "Node.js");
      if (deps.typescript || has("tsconfig.json")) stack.push("TypeScript");
      [["dev", "Dev server"], ["start", "Start"], ["build", "Build"], ["test", "Test (all)"], ["test:unit", "Unit tests"], ["test:e2e", "E2E tests"], ["e2e", "E2E tests"],
       ["lint", "Lint"], ["format", "Format"], ["fmt", "Format"], ["typecheck", "Type-check"], ["type-check", "Type-check"], ["check", "Check"]].forEach(function (k) {
        if (sc[k[0]]) add(k[1], run + " " + k[0]);
      });
      if (deps.vitest) add("Test (one file)", x + " vitest run path/to/file.test.ts");
      else if (deps.jest) add("Test (one file)", x + " jest path/to/file.test.ts");
      if (deps["@playwright/test"]) add("E2E (one spec)", x + " playwright test path/to/spec.ts");
      if ((deps.typescript || has("tsconfig.json")) && !cmds.some(function (c) { return c[0] === "Type-check"; })) add("Type-check", x + " tsc --noEmit");
      notes.push("Use **" + pm + "** only (" + (pm === "npm" ? "package-lock.json" : pm + " lockfile") + " is committed). Don't mix package managers or commit a second lockfile.");
      if (pj.engines && pj.engines.node) notes.push("Node version: `" + pj.engines.node + "`" + (has(".nvmrc") ? " (see `.nvmrc`)" : "") + ".");
      else if (has(".nvmrc") || has(".node-version")) notes.push("Use the Node version in `" + (has(".nvmrc") ? ".nvmrc" : ".node-version") + "`.");
      if (has("pnpm-workspace.yaml") || pj.workspaces || has("turbo.json") || has("nx.json") || has("lerna.json")) {
        stack.push("monorepo");
        notes.push("This is a monorepo" + (has("turbo.json") ? " (Turborepo)" : has("nx.json") ? " (Nx)" : "") + ". Run commands for the package you change, e.g. `" + (pm === "pnpm" ? "pnpm --filter <name> test" : pm === "yarn" ? "yarn workspace <name> test" : "npm test -w <name>") + "`.");
      }
      if (deps.prisma || deps["@prisma/client"]) gotchas.push("Prisma: run `" + x + " prisma generate` after editing `schema.prisma`; ask before creating migrations.");
      if (deps.next) gotchas.push("Next.js: don't edit `.next/`; check which router (`app/` or `pages/`) a route belongs to before adding files.");
    }

    var pp = files["pyproject.toml"] || "", req = has("requirements.txt") || has("requirements-dev.txt");
    if (pp || req || has("setup.py")) {
      stack.push(has("manage.py") ? "Django" : /fastapi/i.test(pp + (files["requirements.txt"] || "")) ? "FastAPI" : /flask/i.test(pp + (files["requirements.txt"] || "")) ? "Flask" : "Python");
      var uv = has("uv.lock"), poetry = has("poetry.lock") || /\[tool\.poetry\]/.test(pp), hatch = /\[tool\.hatch/.test(pp), pdm = has("pdm.lock");
      var pre = uv ? "uv run " : poetry ? "poetry run " : pdm ? "pdm run " : "";
      add("Install", uv ? "uv sync" : poetry ? "poetry install" : pdm ? "pdm install" : pp ? "pip install -e '.[dev]'" : has("requirements-dev.txt") ? "pip install -r requirements-dev.txt" : "pip install -r requirements.txt");
      if (has("tox.ini") || /\[tool\.tox\]/.test(pp)) add("Test matrix", "tox");
      if (has("noxfile.py")) add("Sessions", "nox");
      if (/pytest/i.test(pp + (files["requirements-dev.txt"] || "") + (files["requirements.txt"] || "")) || has("pytest.ini") || has("conftest.py") || top.tests) {
        add("Test (all)", pre + "pytest");
        add("Test (one)", pre + "pytest path/to/test_file.py::test_name -x");
      }
      if (/ruff/.test(pp) || has("ruff.toml") || has(".ruff.toml")) { add("Lint", pre + "ruff check ."); add("Format", pre + "ruff format ."); }
      else if (/black/.test(pp)) add("Format", pre + "black .");
      if (/mypy/.test(pp) || has("mypy.ini")) add("Type-check", pre + "mypy .");
      else if (/pyright/.test(pp) || has("pyrightconfig.json")) add("Type-check", pre + "pyright");
      if (has("manage.py")) { add("Migrate", pre + "python manage.py migrate"); add("Dev server", pre + "python manage.py runserver"); gotchas.push("Django: ask before creating or editing migrations; never edit an applied migration."); }
      if (uv) notes.push("Use **uv** (uv.lock is committed): `uv add <pkg>` to add a dependency, never `pip install` into the project.");
      else if (poetry) notes.push("Use **Poetry** (poetry.lock is committed): `poetry add <pkg>`, never plain pip.");
      if (has(".python-version")) notes.push("Python version: see `.python-version`.");
      if (has(".pre-commit-config.yaml")) add("All pre-commit hooks", "pre-commit run --all-files");
    }
    if (files["go.mod"]) {
      stack.push("Go");
      var gv = (files["go.mod"].match(/^go\s+([\d.]+)/m) || [])[1];
      add("Build", "go build ./..."); add("Test (all)", "go test ./..."); add("Test (one)", "go test ./path/to/pkg -run TestName -v"); add("Vet", "go vet ./...");
      if (has(".golangci.yml") || has(".golangci.yaml") || has(".golangci.toml")) add("Lint", "golangci-lint run");
      add("Format", "gofmt -w .");
      if (gv) notes.push("Go " + gv + " (from go.mod).");
      if (top.internal) notes.push("`internal/` packages can't be imported from outside this module; keep new private code there.");
    }
    if (files["Cargo.toml"]) {
      stack.push("Rust");
      var ws = /\[workspace\]/.test(files["Cargo.toml"]);
      add("Build", "cargo build" + (ws ? " --workspace" : "")); add("Test (all)", "cargo test" + (ws ? " --workspace" : ""));
      add("Lint", "cargo clippy --all-targets" + (ws ? " --workspace" : "") + " -- -D warnings"); add("Format", "cargo fmt --all");
      if (ws) notes.push("Cargo workspace: use `-p <crate>` to build or test one crate.");
    }
    if (files.Gemfile !== undefined && has("Gemfile")) {
      var rails = has("bin/rails") || /rails/.test(files.Gemfile || "");
      stack.push(rails ? "Rails" : "Ruby");
      add("Install", "bundle install");
      add("Test (all)", top.spec ? "bundle exec rspec" : rails ? "bin/rails test" : "bundle exec rake test");
      if (has(".rubocop.yml")) add("Lint", "bundle exec rubocop");
      if (rails) gotchas.push("Rails: ask before generating migrations; run `bin/rails db:migrate` after pulling new ones.");
    }
    if (has("composer.json")) { stack.push("PHP"); add("Install", "composer install"); if (has("phpunit.xml") || has("phpunit.xml.dist")) add("Test (all)", "vendor/bin/phpunit"); }
    if (has("pom.xml")) { stack.push("Java (Maven)"); add("Build + test", has("mvnw") ? "./mvnw verify" : "mvn verify"); }
    if (has("build.gradle") || has("build.gradle.kts")) { stack.push("JVM (Gradle)"); add("Build + test", has("gradlew") ? "./gradlew build" : "gradle build"); }

    var mk = files.Makefile || "";
    ["test", "lint", "check", "build", "fmt", "format", "typecheck", "ci"].forEach(function (t) {
      if (new RegExp("^" + t + "\\s*:", "m").test(mk)) add("make " + t, "make " + t);
    });
    var just = files.justfile || files.Justfile || "";
    ["test", "lint", "check", "fmt"].forEach(function (t) { if (new RegExp("^" + t + "\\b.*:", "m").test(just)) add("just " + t, "just " + t); });

    // What CI actually runs: the strongest evidence of the real commands.
    var ci = [];
    Object.keys(files).forEach(function (f) {
      if (f.indexOf(".github/workflows/") !== 0) return;
      ciCommands(files[f]).forEach(function (c) {
        if (CHECK.test(c) && c.length < 140 && !/^(echo|cd|export|curl|wget|sudo|apt|brew|choco)\b/.test(c) && ci.indexOf(c) === -1) ci.push(c);
      });
    });
    ci = ci.slice(0, 10);

    var checks = cmds.filter(function (c) { return /^(Lint|Type-check|Test \(all\)|Vet|Check)$/.test(c[0]); }).map(function (c) { return c[1]; });

    var existing = ["AGENTS.md", "CLAUDE.md", ".cursorrules", ".github/copilot-instructions.md", "GEMINI.md"].filter(has);
    if (paths.some(function (p) { return p.indexOf(".cursor/rules/") === 0; })) existing.push(".cursor/rules/");

    var gi = (files[".gitignore"] || "").split(/\r?\n/).map(function (l) { return l.trim().replace(/^\/|\/$/g, ""); });
    var genDirs = GEN.filter(function (d) { return gi.indexOf(d) !== -1 || (top[d] && d !== "vendor"); });
    var dirs = Object.keys(top).filter(function (d) { return d[0] !== "." && GEN.indexOf(d) === -1; }).sort().slice(0, 14);
    var testsNear = paths.some(function (p) { return /(\.test|\.spec)\.[jt]sx?$|_test\.go$/.test(p) && !/^(tests?|e2e|spec)\//.test(p); });

    var L = [];
    L.push("# AGENTS.md", "");
    L.push("<!-- Draft generated by Ready Repo (https://jackgreeves181-oss.github.io/arena-sites/ready-repo/generator/) from " + o.owner + "/" + o.repo + "@" + o.ref + ". Check every command before you commit it. -->", "");
    L.push("## Project overview", "");
    L.push((meta.description ? meta.description.replace(/\s+/g, " ").trim() : "TODO: one or two sentences on what this project does and who uses it.") + "");
    L.push("", "Stack: " + (stack.length ? stack.join(", ") : (meta.language || "TODO")) + ".", "");
    L.push("## Commands", "", "Run from the repo root.", "", "| Task | Command |", "|---|---|");
    if (cmds.length) cmds.forEach(function (c) { L.push("| " + c[0] + " | `" + c[1] + "` |"); });
    else L.push("| TODO | `TODO` |");
    if (checks.length) L.push("| **Before you finish** | `" + checks.join(" && ") + "` |");
    if (ci.length) {
      L.push("", "CI (`.github/workflows/`) runs these, so a change should pass them locally:", "");
      ci.forEach(function (c) { L.push("- `" + c.replace(/`/g, "'") + "`"); });
    }
    L.push("", "## Project layout", "");
    if (dirs.length) dirs.forEach(function (d) { L.push("- `" + d + "/`: " + (DIRS[d.toLowerCase()] || "TODO")); });
    else L.push("- TODO");
    genDirs.forEach(function (d) { L.push("- `" + d + "/`: build output or dependencies. **Never edit by hand.**"); });
    L.push("", "## Conventions", "");
    notes.forEach(function (n) { L.push("- " + n); });
    if (testsNear) L.push("- Tests live next to the code they cover; add new tests the same way.");
    else if (top.tests || top.test || top.spec) L.push("- Tests live in `" + (top.tests ? "tests" : top.test ? "test" : "spec") + "/`, mirroring the source layout.");
    L.push("- Match the style of the surrounding code; reuse existing helpers before adding new ones.");
    L.push("- TODO: naming, error handling, logging, where new modules go.");
    L.push("", "## Workflow", "");
    L.push("- Make the smallest change that solves the task. Don't refactor unrelated code.");
    L.push("- Add or update tests for every behaviour change.");
    L.push("- Run the **Before you finish** command and fix failures. Never skip, delete or weaken a test to make it pass.");
    L.push("- TODO: branch naming and commit message style.");
    L.push("", "## Ask before you", "");
    L.push("- add, remove or upgrade dependencies", "- change public APIs, database schemas or migrations", "- edit CI, release or deployment files (`.github/`, Dockerfiles, infra)");
    L.push("", "## Never", "");
    L.push("- read, print or commit secrets: `.env*`, keys, tokens, credentials", "- push to the default branch (`" + (meta.default_branch || "main") + "`) or rewrite published history");
    if (gotchas.length) { L.push("", "## Gotchas", ""); gotchas.forEach(function (g) { L.push("- " + g); }); }
    L.push("");

    var C = ["# CLAUDE.md", "", "@AGENTS.md", "", "<!-- Claude Code reads this file; the line above imports AGENTS.md so every agent shares one set of instructions. Put Claude-only notes below. -->", ""];
    return { md: L.join("\n"), claude: C.join("\n"), stack: stack, ncmd: cmds.length, nci: ci.length, existing: existing };
  }

  function download(name, text) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
    a.download = name; document.body.appendChild(a); a.click(); a.remove();
  }
  document.querySelectorAll("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var t = $(b.getAttribute("data-copy")).value;
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () {
        var o = b.textContent; b.textContent = "Copied"; setTimeout(function () { b.textContent = o; }, 1500);
      }).catch(function () { $(b.getAttribute("data-copy")).select(); });
    });
  });
  document.querySelectorAll("[data-dl]").forEach(function (b) {
    b.addEventListener("click", function () { download(b.getAttribute("data-name"), $(b.getAttribute("data-dl")).value); });
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var o = parse(input.value);
    if (!o) { say("Paste a GitHub repo URL like https://github.com/owner/repo", true); return; }
    out.hidden = true; say("Reading " + o.owner + "/" + o.repo + " ...");
    var meta;
    j("https://api.github.com/repos/" + o.owner + "/" + o.repo).then(function (m) {
      meta = m; o.owner = m.owner.login; o.repo = m.name; o.ref = o.ref || m.default_branch;
      return j("https://api.github.com/repos/" + o.owner + "/" + o.repo + "/git/trees/" + encodeURIComponent(o.ref) + "?recursive=1");
    }).then(function (t) {
      var tree = t.tree || [];
      var want = ["package.json", "pyproject.toml", "requirements.txt", "requirements-dev.txt", "go.mod", "Cargo.toml", "Gemfile", "Makefile", "justfile", "Justfile", ".gitignore"];
      var wf = tree.filter(function (x) { return /^\.github\/workflows\/[^/]+\.ya?ml$/.test(x.path); }).map(function (x) { return x.path; }).slice(0, 6);
      var list = want.filter(function (p) { return tree.some(function (x) { return x.path === p; }); }).concat(wf);
      say("Reading " + list.length + " config files ...");
      return Promise.all(list.map(function (p) { return raw(o, p).then(function (s) { return [p, s]; }); })).then(function (pairs) {
        var files = {}; pairs.forEach(function (p) { files[p[0]] = p[1]; });
        return { tree: tree, files: files, truncated: t.truncated };
      });
    }).then(function (r) {
      var g = generate(o, meta, r.tree, r.files);
      md.value = g.md; claude.value = g.claude;
      summary.innerHTML = "";
      var li = function (t) { var x = document.createElement("li"); x.textContent = t; summary.appendChild(x); };
      li("Stack detected: " + (g.stack.join(", ") || "not recognised (fill in the TODOs)"));
      li(g.ncmd + " commands found in package files" + (g.nci ? ", plus " + g.nci + " check commands from CI workflows" : ""));
      if (g.existing.length) li("This repo already has: " + g.existing.join(", ") + ". Compare before replacing anything.");
      if (r.truncated) li("Very large repo: GitHub returned a partial file list, so the layout section may be incomplete.");
      buy.href = TAILORED + "?client_reference_id=" + encodeURIComponent((o.owner + "__" + o.repo).replace(/[^A-Za-z0-9_-]/g, "-")).slice(0, 190);
      $("buy-repo").textContent = o.owner + "/" + o.repo;
      out.hidden = false; say("Done. Review the draft below: every TODO is something only you (or we) can know.");
      try { history.replaceState(null, "", "?repo=" + encodeURIComponent(o.owner + "/" + o.repo)); } catch (e) {}
      out.scrollIntoView({ behavior: "smooth", block: "start" });
    }).catch(function (err) { say(err.message || "Something went wrong reading that repo.", true); });
  });

  var q = new URLSearchParams(location.search).get("repo");
  if (q) { input.value = q; form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event("submit")); }
})();
