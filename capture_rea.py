#!/usr/bin/env python3
# Optional helper: pip install 'mcp>=2,<3'
# Usage: capture_rea.py BINARY OUTPUT -- COMMAND [ARGS...]
import argparse
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def format_capture_error(exc):
    """Flatten nested BaseExceptionGroup errors into readable leaf messages."""
    def leaves(err):
        if isinstance(err, BaseExceptionGroup):
            for sub in err.exceptions:
                yield from leaves(sub)
            return
        name = type(err).__name__
        text = str(err)
        yield f"{name}: {text}" if text else name
    return "\n".join(leaves(exc))


def rea_environment():
    keys = (
        "JAVA_HOME",
        "GHIDRA_INSTALL_DIR",
        "GHIDRA_HEADLESS_MAXMEM",
        "TEMP",
        "TMP",
        "REA_GHIDRA_STARTUP_TIMEOUT_MS",
        "REA_MCP_MAX_RESPONSE_BYTES",
    )
    return {key: os.environ[key] for key in keys if key in os.environ}


def format_rea_error(response):
    """Return a bounded human-readable description of an MCP tool failure."""
    payload = None
    structured = getattr(response, "structured_content", None)
    if isinstance(structured, dict):
        payload = structured
    else:
        for item in getattr(response, "content", []) or []:
            text = getattr(item, "text", None)
            if not isinstance(text, str):
                continue
            stripped = text.strip()
            if not stripped.startswith("{"):
                continue
            try:
                parsed = json.loads(stripped)
            except (ValueError, TypeError):
                continue
            if isinstance(parsed, dict):
                payload = parsed
                break
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            code = error.get("code")
            message = error.get("message")
            if code is not None and message is not None:
                return "error {}: {}".format(code, str(message)[:500])[:500]
            if message is not None:
                return "error: {}".format(str(message)[:500])[:500]
    for item in getattr(response, "content", []) or []:
        text = getattr(item, "text", None)
        if isinstance(text, str) and text.strip():
            return text.strip()[:500]
    return "error: unknown MCP tool failure"


def unwrap(res):
    if res.is_error:
        raise RuntimeError(format_rea_error(res))
    sc = getattr(res, 'structured_content', None)
    if sc is not None:
        return sc
    for c in res.content:
        if getattr(c, 'type', None) == 'text':
            return json.loads(c.text)
    raise RuntimeError('no usable response content')


async def main(binary, output, cmd):
    params = StdioServerParameters(command=cmd[0], args=cmd[1:], env=rea_environment())
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            await s.initialize()
            try:
                unwrap(await s.call_tool('open_binary', {'path': os.path.abspath(binary), 'provider_id': 'ghidra'}))
                overview = unwrap(await s.call_tool('binary_overview', {}))
                procedures = unwrap(await s.call_tool('list_procedures', {'detail': 'complete'}))
            finally:
                await s.call_tool('close_binary', {})
    out = os.path.abspath(output)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'overview': overview, 'procedures': procedures}, f, indent=2)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(prog='capture_rea.py')
    ap.add_argument('binary')
    ap.add_argument('output')
    argv = sys.argv[1:]
    if '--' not in argv or argv[-1] == '--':
        ap.error('expected -- COMMAND [ARGS...]')
    separator = argv.index('--')
    ns = ap.parse_args(argv[:separator])
    try:
        asyncio.run(main(ns.binary, ns.output, argv[separator + 1:]))
    except Exception as e:
        print(f'capture_rea.py failed: {format_capture_error(e)}', file=sys.stderr)
        sys.exit(1)
