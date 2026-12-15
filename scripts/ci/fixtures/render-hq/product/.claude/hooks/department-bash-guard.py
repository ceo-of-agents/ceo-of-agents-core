#!/usr/bin/env python3
"""PreToolUse hook: keep a department agent's own Bash and PowerShell calls
to git, gh, tests, builds and single spot checks.

A department agent plans and verifies; file writes, sweeps and bulk reads go to
its worker and reader. This hook reads the hook JSON on stdin and either prints
nothing (allow) or prints a deny decision whose reason the model sees.

It fails open: on any unexpected error it allows the command and says so in a
system message. It never exits non-zero on purpose.

Python 3.9+, standard library only.
"""
import json
import os
import re
import sys

DENY_MESSAGE = (
    "Blocked: {reason}. As a department agent you plan and verify; hand file "
    "writes and commands like this to your {worker} and bulk reading to your "
    "{reader}, with a self-contained brief. Your own Bash is for git, gh, "
    "tests, builds and single spot checks."
)

RUNNERS = {
    "npm", "npx", "pnpm", "pnpx", "yarn", "bun", "bunx", "deno", "make",
    "cmake", "ctest", "ninja", "cargo", "go", "mvn", "mvnw", "gradle",
    "gradlew", "dotnet", "swift", "mix", "bundle", "rake", "rspec",
    "composer", "phpunit", "pytest", "tox", "nox", "jest", "vitest", "tsc",
    "eslint", "prettier", "ruff", "mypy", "flake8", "black", "just", "task",
    "claude",
}
RUN_ONLY = {"uv", "poetry"}
PY_NAMES = {"python", "python3", "py"}
PY_MODULES = {"pytest", "unittest", "mypy", "ruff", "compileall", "json.tool"}
NODE_EXT = (".js", ".mjs", ".cjs", ".ts")
SHELLS = {"sh": ".sh", "bash": ".sh", "zsh": ".sh", "pwsh": ".ps1"}
PLAIN_SPOT = {
    "pwd", "which", "where", "type", "echo", "printf", "date", "uname",
    "whoami", "true", "false", "test", "[", "stat", "file", "basename",
    "dirname", "realpath",
}
DENIED = {
    "xargs", "awk", "gawk", "perl", "ruby", "tee", "rm", "mv", "cp", "mkdir",
    "rmdir", "touch", "chmod", "chown", "ln", "dd", "truncate", "patch",
    "curl", "wget", "scp", "rsync", "eval", "source", ".", "exec", "sudo",
    "open", "code", "vim", "nano", "apply_patch",
}
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

PS_SIMPLE = {
    "get-location", "pwd", "test-path", "get-command", "write-output", "echo",
    "get-date", "resolve-path", "split-path", "measure-object",
    "select-object", "sort-object", "where-object", "format-table",
    "format-list", "out-string",
}
PS_CONTENT = {"get-content", "gc", "cat", "type"}
PS_LIST = {"get-childitem", "gci", "ls", "dir"}
PS_SEARCH = {"select-string", "sls"}


class Deny(Exception):
    pass


# --------------------------------------------------------------------------
# Lexer
# --------------------------------------------------------------------------

def lex(cmd, ps):
    """Return (tokens, first_hard_reason, parse_error).

    Tokens: ("w", text), ("op", text) or ("r", kind, fd, target) where kind is
    ">" (output), "dup" (fd duplication) or "<" (input). Quotes are removed
    from words. first_hard_reason is the first command or process
    substitution, here-string or heredoc seen outside single quotes.
    """
    toks = []
    buf = []
    st = {"has": False, "pending": None, "hard": None}
    esc = "`" if ps else "\\"
    n = len(cmd)

    def hard(reason):
        if st["hard"] is None:
            st["hard"] = reason

    def flush():
        if st["has"]:
            word = "".join(buf)
            p = st["pending"]
            if p is not None:
                t = toks[p]
                toks[p] = ("r", t[1], t[2], word)
                st["pending"] = None
            else:
                toks.append(("w", word))
        del buf[:]
        st["has"] = False

    def redirect(kind, fd):
        toks.append(("r", kind, fd, None))
        st["pending"] = len(toks) - 1

    i = 0
    err = None
    while i < n:
        c = cmd[i]
        nxt = cmd[i + 1] if i + 1 < n else ""
        if c in " \t\r":
            flush()
            i += 1
        elif c == "\n":
            flush()
            st["pending"] = None
            toks.append(("op", "\n"))
            i += 1
        elif c == "#" and not st["has"]:
            while i < n and cmd[i] != "\n":
                i += 1
        elif c == esc:
            if i + 1 < n:
                if cmd[i + 1] == "\n":
                    i += 2
                    continue
                buf.append(cmd[i + 1])
                st["has"] = True
                i += 2
            else:
                i += 1
        elif c == "'":
            j = i + 1
            closed = False
            while j < n:
                if cmd[j] == "'":
                    if ps and j + 1 < n and cmd[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    closed = True
                    break
                buf.append(cmd[j])
                j += 1
            st["has"] = True
            if not closed:
                err = "unterminated quote"
                i = n
            else:
                i = j + 1
        elif c == '"':
            j = i + 1
            closed = False
            while j < n:
                d = cmd[j]
                if d == '"':
                    closed = True
                    break
                if d == esc and j + 1 < n:
                    e = cmd[j + 1]
                    if ps or e in '$`"\\':
                        buf.append(e)
                    elif e == "\n":
                        pass
                    else:
                        buf.append(d + e)
                    j += 2
                    continue
                if d == "$" and j + 1 < n and cmd[j + 1] == "(":
                    hard("command substitution")
                if d == "`" and not ps:
                    hard("command substitution")
                buf.append(d)
                j += 1
            st["has"] = True
            if not closed:
                err = "unterminated quote"
                i = n
            else:
                i = j + 1
        elif c == "$" and nxt == "(":
            hard("command substitution")
            buf.append(c)
            st["has"] = True
            i += 1
        elif c == "`" and not ps:
            hard("command substitution")
            i += 1
        elif ps and c == "@" and nxt in ("'", '"'):
            hard("here-string")
            buf.append(c)
            st["has"] = True
            i += 1
        elif c == "<" and not ps:
            if nxt == "<":
                hard("heredoc or here-string")
                i += 2
            elif nxt == "(":
                hard("process substitution")
                i += 2
            else:
                flush()
                redirect("<", None)
                i += 1
        elif c == ">":
            if not ps and nxt == "(":
                hard("process substitution")
                i += 2
                continue
            fd = None
            if st["has"] and "".join(buf).isdigit():
                fd = "".join(buf)
                del buf[:]
                st["has"] = False
            else:
                flush()
            if nxt == ">":
                kind, i = ">", i + 2
            elif nxt == "|" and not ps:
                kind, i = ">", i + 2
            elif nxt == "&":
                kind, i = "dup", i + 2
            else:
                kind, i = ">", i + 1
            redirect(kind, fd)
        elif c == "&":
            if nxt == "&":
                flush()
                toks.append(("op", "&&"))
                i += 2
            elif nxt == ">" and not ps:
                flush()
                i += 2
                if i < n and cmd[i] == ">":
                    i += 1
                redirect(">", "&")
            elif ps:
                buf.append(c)
                st["has"] = True
                i += 1
            else:
                flush()
                toks.append(("op", "&"))
                i += 1
        elif c == "|":
            flush()
            if nxt == "|":
                toks.append(("op", "||"))
                i += 2
            elif nxt == "&" and not ps:
                toks.append(("op", "|"))
                i += 2
            else:
                toks.append(("op", "|"))
                i += 1
        elif c == ";":
            flush()
            toks.append(("op", ";"))
            i += 1
        else:
            buf.append(c)
            st["has"] = True
            i += 1
    flush()
    return toks, st["hard"], err


def check_redirects(toks, ps):
    for t in toks:
        if t[0] != "r" or t[1] == "<":
            continue
        _, kind, _fd, target = t
        if target is None:
            raise Deny("output redirect to a file")
        if kind == "dup":
            if target in ("1", "2", "-"):
                continue
            raise Deny("output redirect to a file")
        ok = ("/dev/null", "$null") if ps else ("/dev/null",)
        if target.lower() in ok:
            continue
        raise Deny("output redirect to a file")


def segments(toks):
    segs = []
    cur = []
    piped = False
    for t in toks:
        if t[0] == "w":
            cur.append(t[1])
        elif t[0] == "op":
            if cur:
                segs.append((cur, piped))
            cur = []
            piped = t[1] == "|"
        # redirects were checked already and are dropped
    if cur:
        segs.append((cur, piped))
    return segs


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def cmdname(word):
    name = word.replace("\\", "/").rsplit("/", 1)[-1].lower()
    for suf in (".exe", ".cmd"):
        if name.endswith(suf):
            name = name[: -len(suf)]
    return name


def scan(args, short_val="", long_val=()):
    """Split args into options [(name, value)] and operands."""
    opts = []
    ops = []
    i = 0
    while i < len(args):
        a = args[i]
        i += 1
        if a == "--":
            ops.extend(args[i:])
            break
        if a == "-":
            continue
        if a.startswith("--"):
            name, eq, val = a.partition("=")
            if eq:
                opts.append((name, val))
            elif name[2:] in long_val and i < len(args):
                opts.append((name, args[i]))
                i += 1
            else:
                opts.append((name, None))
        elif a.startswith("-") and len(a) > 1:
            cluster = a[1:]
            for k, ch in enumerate(cluster):
                if ch in short_val:
                    rest = cluster[k + 1:]
                    if rest:
                        opts.append(("-" + ch, rest))
                    elif i < len(args):
                        opts.append(("-" + ch, args[i]))
                        i += 1
                    else:
                        opts.append(("-" + ch, None))
                    break
                opts.append(("-" + ch, None))
        else:
            ops.append(a)
    return opts, ops


def names_of(opts):
    return {o[0] for o in opts}


def is_file(cwd, path):
    return os.path.isfile(os.path.join(cwd, path))


# --------------------------------------------------------------------------
# Shared families (Bash and PowerShell)
# --------------------------------------------------------------------------

def check_python(args):
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-m" or (a.startswith("-m") and not a.startswith("--") and len(a) > 2):
            mod = a[2:] if len(a) > 2 else (args[i + 1] if i + 1 < len(args) else "")
            if mod in PY_MODULES:
                return None
            return "`python -m %s` is not allowed here" % mod
        if a in ("-W", "-X"):
            i += 2
            continue
        if a.startswith("-") and a != "-":
            if not a.startswith("--") and "c" in a[1:]:
                return "inline code is not allowed here"
            i += 1
            continue
        if a.endswith(".py"):
            return None
        return "only `-m <test module>` or a `.py` script is allowed"
    return "only `-m <test module>` or a `.py` script is allowed"


def check_node(args):
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-e", "--eval", "-p", "--print", "-pe") or a.startswith("--eval=") or a.startswith("--print="):
            return "inline code is not allowed here"
        if a == "--test" or a.startswith("--test-"):
            return None
        if a in ("-r", "--require", "--import", "--loader"):
            i += 2
            continue
        if a.startswith("-") and a != "-":
            i += 1
            continue
        if a.endswith(NODE_EXT):
            return None
        return "only `--test` or a script file is allowed"
    return "only `--test` or a script file is allowed"


def check_shell(name, args):
    suffix = SHELLS[name]
    if not args:
        return "only a script path ending in %s is allowed" % suffix
    first = args[0]
    if first.startswith("-") and "c" in first.lstrip("-").lower() and first.lower() in ("-c", "-command", "-lc", "-ec"):
        return "inline shell is not allowed here"
    if first.endswith(suffix):
        return None
    if first.startswith("-"):
        return "inline shell is not allowed here"
    return "only a script path ending in %s is allowed" % suffix


def check_shared(name, args):
    """Return (handled, reason)."""
    if name in ("git", "gh") or name in RUNNERS:
        return True, None
    if name in RUN_ONLY:
        if args and args[0] == "run":
            return True, None
        return True, "`%s` is only allowed as `%s run`" % (name, name)
    if name in PY_NAMES:
        return True, check_python(args)
    if name == "node":
        return True, check_node(args)
    if name in SHELLS:
        return True, check_shell(name, args)
    return False, None


# --------------------------------------------------------------------------
# Bash flavour
# --------------------------------------------------------------------------

def one_operand(name, ops, limit=1):
    if len(ops) > limit:
        return "`%s` of more than one file" % name
    return None


def check_grep(name, args, cwd, piped):
    rg = name == "rg"
    if rg:
        short_val = "efgtTmABCjMrE"
        long_val = {
            "regexp", "file", "glob", "type", "type-not", "max-count",
            "after-context", "before-context", "context", "threads",
            "max-columns", "replace", "max-depth", "iglob", "encoding", "pre",
            "sort", "sortr", "type-add", "type-clear", "ignore-file",
            "max-filesize", "colors", "color",
        }
    else:
        short_val = "efmABCdD"
        long_val = {
            "regexp", "file", "max-count", "after-context", "before-context",
            "context", "directories", "devices", "include", "exclude",
            "exclude-dir", "exclude-from", "label",
        }
    opts, ops = scan(args, short_val, long_val)
    names = names_of(opts)
    if not rg:
        if names & {"-r", "-R", "--recursive", "--dereference-recursive"}:
            return "`grep -r` searches the tree"
        for o, v in opts:
            if o in ("-d", "--directories") and v == "recurse":
                return "`grep -d recurse` searches the tree"
    has_pat = bool(names & {"-e", "-f", "--regexp", "--file", "--files", "--type-list"})
    if not has_pat and ops:
        ops = ops[1:]
    if not ops:
        if rg and not piped:
            return "`rg` without a single file sweeps the tree"
        return None
    if len(ops) > 1:
        return "`%s` of more than one file" % name
    if not is_file(cwd, ops[0]):
        if rg:
            return "`rg` without a single file sweeps the tree"
        return "`grep` across a folder is a sweep"
    return None


def check_sed(args):
    opts, ops = scan(args, "efl", {"expression", "file", "line-length"})
    for o, _v in opts:
        if o == "-i" or o.startswith("--in-place"):
            return "`sed -i` edits files in place"
    has_script = bool(names_of(opts) & {"-e", "-f", "--expression", "--file"})
    if not has_script:
        if not ops:
            return "`sed` needs a script"
        ops = ops[1:]
    if len(ops) > 1:
        return "`sed` of more than one file"
    return None


def check_jq(args):
    ops = []
    fromfile = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            ops.extend(args[i + 1:])
            break
        if a in ("--arg", "--argjson", "--slurpfile", "--rawfile"):
            i += 3
            continue
        if a in ("-f", "--from-file"):
            fromfile = True
            i += 2
            continue
        if a in ("--indent", "-L"):
            i += 2
            continue
        if a in ("--args", "--jsonargs"):
            break
        if a.startswith("-") and a != "-":
            i += 1
            continue
        ops.append(a)
        i += 1
    files = ops if fromfile else ops[1:]
    if len(files) > 1:
        return "`jq` of more than one file"
    return None


def check_bash_command(name, args, cwd, piped):
    handled, reason = check_shared(name, args)
    if handled:
        return reason
    if name == "command":
        if args and args[0] in ("-v", "-V"):
            return None
        return "`command` is not allowed here except `command -v`"
    if name == "find":
        return "`find` sweeps the tree"
    if name in DENIED:
        return "`%s` is not allowed here" % name
    if name in PLAIN_SPOT:
        return None
    if name == "ls":
        opts, _ = scan(args, "IwT", {"ignore", "width", "tabsize", "time-style", "block-size"})
        if names_of(opts) & {"-R", "--recursive"}:
            return "recursive listing is a sweep"
        return None
    if name == "cat":
        return one_operand(name, scan(args)[1])
    if name in ("head", "tail"):
        return one_operand(name, scan(args, "nc", {"lines", "bytes"})[1])
    if name == "wc":
        return one_operand(name, scan(args)[1])
    if name == "sort":
        opts, ops = scan(args, "kotST", {"key", "field-separator", "output", "buffer-size", "temporary-directory", "parallel"})
        if names_of(opts) & {"-o", "--output"}:
            return "`sort -o` writes a file"
        return one_operand(name, ops)
    if name == "uniq":
        return one_operand(name, scan(args, "fsw", {"skip-fields", "skip-chars", "check-chars"})[1])
    if name == "cut":
        return one_operand(name, scan(args, "dfcb", {"delimiter", "fields", "characters", "bytes", "output-delimiter"})[1])
    if name == "tr":
        if len(scan(args)[1]) > 2:
            return "`tr` has too many operands"
        return None
    if name == "jq":
        return check_jq(args)
    if name == "diff":
        opts, ops = scan(args, "UCxXILW", {"unified", "context", "exclude", "exclude-from", "ignore-matching-lines", "label", "width"})
        if names_of(opts) & {"-r", "-R", "--recursive"}:
            return "`diff -r` sweeps the tree"
        return one_operand(name, ops, 2)
    if name in ("grep", "egrep", "fgrep", "rg"):
        return check_grep("rg" if name == "rg" else "grep", args, cwd, piped)
    if name == "sed":
        return check_sed(args)
    return "unknown command `%s`" % name


def check_bash_segment(words, piped, cwd):
    words = list(words)
    while True:
        while words and ASSIGN.match(words[0]):
            words.pop(0)
        if not words:
            return None
        name = cmdname(words[0])
        if name in ("cd", "pushd", "popd"):
            return None
        if name == "env":
            words = words[1:]
            while words and ASSIGN.match(words[0]):
                words.pop(0)
            if words and words[0].startswith("-"):
                return "`env` options are not allowed here"
            continue
        if name in ("time", "nohup"):
            words = words[1:]
            continue
        if name == "timeout":
            words = words[1:]
            while words and words[0].startswith("-"):
                words.pop(0)
            if words:
                words.pop(0)
            continue
        break
    return check_bash_command(name, words[1:], cwd, piped)


# --------------------------------------------------------------------------
# PowerShell flavour
# --------------------------------------------------------------------------

def ps_scan(args, value_params):
    named = {}
    pos = []
    i = 0
    while i < len(args):
        a = args[i]
        i += 1
        if len(a) > 1 and a[0] == "-" and a[1].isalpha():
            name, colon, val = a[1:].partition(":")
            name = name.lower()
            if colon:
                named[name] = val
            elif name in value_params and i < len(args):
                named[name] = args[i]
                i += 1
            else:
                named[name] = None
        else:
            pos.append(a)
    return named, pos


def ps_recurse(named):
    return any(n and ("recurse".startswith(n) or n == "depth") for n in named)


def ps_paths(named, pos):
    out = []
    for k in ("path", "literalpath"):
        if named.get(k):
            out.extend(p for p in named[k].split(",") if p)
    for p in pos:
        out.extend(x for x in p.split(",") if x)
    return out


def check_ps_command(name, args, cwd, piped):
    if name in PS_SIMPLE:
        return None
    if name in PS_CONTENT:
        named, pos = ps_scan(args, {
            "totalcount", "head", "tail", "encoding", "readcount",
            "delimiter", "first", "last", "skip", "stream", "filter",
            "include", "exclude",
        })
        if ps_recurse(named):
            return "`%s -Recurse` is a sweep" % name
        if len(ps_paths(named, pos)) > 1:
            return "`%s` of more than one file" % name
        return None
    if name in PS_LIST:
        named, _pos = ps_scan(args, {"filter", "include", "exclude", "depth"})
        if ps_recurse(named):
            return "recursive listing is a sweep"
        return None
    if name in PS_SEARCH:
        named, pos = ps_scan(args, {
            "pattern", "path", "literalpath", "context", "encoding",
            "include", "exclude", "culture",
        })
        if ps_recurse(named):
            return "`%s -Recurse` is a sweep" % name
        if "pattern" not in named and pos:
            pos = pos[1:]
        paths = ps_paths(named, pos)
        if not paths:
            if piped:
                return None
            return "`%s` without a single file sweeps the tree" % name
        if len(paths) > 1:
            return "`%s` of more than one file" % name
        if not is_file(cwd, paths[0]):
            return "`%s` across a folder is a sweep" % name
        return None
    handled, reason = check_shared(name, args)
    if handled:
        return reason
    return "`%s` is not allowed here" % name


def check_ps_segment(words, piped, cwd):
    if not words:
        return None
    return check_ps_command(cmdname(words[0]), words[1:], cwd, piped)


# --------------------------------------------------------------------------
# Entry
# --------------------------------------------------------------------------

def analyse(command, cwd, ps):
    """Return a short deny reason, or None to allow."""
    try:
        toks, hard, err = lex(command, ps)
        if hard:
            raise Deny(hard)
        check_redirects(toks, ps)
        if err:
            raise Deny("could not parse the command")
        for words, piped in segments(toks):
            reason = (check_ps_segment if ps else check_bash_segment)(words, piped, cwd)
            if reason:
                raise Deny(reason)
    except Deny as d:
        return str(d)
    return None


def names_for(agent):
    if isinstance(agent, str) and re.match(r"^[A-Za-z0-9_.-]+$", agent):
        return "`%s-worker`" % agent, "`%s-reader`" % agent
    return "worker", "reader"


def run():
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("input is not a JSON object")
    tool = data.get("tool_name")
    if tool not in ("Bash", "PowerShell"):
        return None
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict) or not isinstance(tool_input.get("command"), str):
        raise ValueError("no command in tool_input")
    cwd = data.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        cwd = os.getcwd()
    reason = analyse(tool_input["command"], cwd, tool == "PowerShell")
    if reason is None:
        return None
    worker, reader = names_for(data.get("agent_type"))
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": DENY_MESSAGE.format(
                reason=reason, worker=worker, reader=reader
            ),
        }
    }


def main():
    try:
        out = run()
    except Exception as e:  # fail open on anything unexpected
        msg = ("%s: %s" % (type(e).__name__, e)).replace("\n", " ")[:120]
        out = {
            "systemMessage": "Department Bash guard could not check this command and allowed it: " + msg
        }
    if out is not None:
        sys.stdout.write(json.dumps(out, ensure_ascii=True))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
