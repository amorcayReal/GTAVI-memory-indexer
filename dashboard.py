import html


def render_dashboard(reports):
    e = html.escape
    rows_html = []
    for i, r in enumerate(reports):
        c = r.get("counts", {})
        related = r.get("related_counts", {})
        cand = r.get("candidates", 0)
        done = c.get("documented", 0) + c.get("corroborated", 0)
        pct = 100 * done // cand if cand else 0
        body = []
        for row in r.get("rows", []):
            ids = ", ".join(e(x) for x in row.get("record_ids", []))
            body.append("<tr data-status=\"%s\"><td>0x%X</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                        % (e(row["status"]), row["rva"], e(row["name"]), e(row["status"]), ids))
        rows_html.append(
            "<section class=\"build\" data-build=\"%s\"><h2>Build %s</h2><p>SHA %s | total %d | candidates %d</p>"
            "<ul><li>todo %d</li><li>in-progress %d</li><li>documented %d</li><li>corroborated %d</li></ul>"
            "<p>Structure records %d | Relation records %d</p>"
            "<div class=\"bar\"><span style=\"width:%d%%\"></span></div><p>%d/%d documented+corroborated</p>"
            "<div class=\"scroll\"><table><thead><tr><th>RVA</th><th>Name</th><th>Status</th><th>Records</th></tr></thead>"
            "<tbody>%s</tbody></table></div></section>"
            % (e(r["sha256"]), e(r["sha256"][:12]), e(r["sha256"]), r.get("total", 0), r.get("candidates", 0),
               c.get("todo", 0), c.get("in-progress", 0), c.get("documented", 0), c.get("corroborated", 0),
               related.get("structure", 0), related.get("relation", 0), pct, done, cand, "".join(body)))
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>GTA VI Index Tracking</title>"
            "<style>body{font-family:system-ui;margin:16px;color:#222;background:#fafafa}"
            ".build{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin:12px 0}"
            ".bar{height:10px;background:#eee;border-radius:5px}.bar span{display:block;height:10px;background:#2a7}\n"
            "table{border-collapse:collapse;width:100%}th,td{padding:6px;border-bottom:1px solid #eee;text-align:left}"
            ".scroll{overflow-x:auto}.build p{overflow-wrap:anywhere}label{display:inline-block;margin:4px 8px 4px 0}</style></head><body>"
            "<h1>GTA VI Index Tracking</h1><div class=\"filters\">"
            "<label>Build <input id=\"fb\" placeholder=\"sha prefix\"></label>"
            "<label>Status <select id=\"fs\"><option value=\"\">all</option></select></label>"
            "<label>Substring <input id=\"fq\" placeholder=\"name or record\"></label></div>"
            + "".join(rows_html) +
            "<script>(function(){const sections=document.querySelectorAll('.build');"
            "const build=document.getElementById('fb'),status=document.getElementById('fs'),query=document.getElementById('fq');"
            "for(const value of ['todo','in-progress','documented','corroborated']){"
            "const option=document.createElement('option');option.value=option.textContent=value;status.appendChild(option);}"
            "function run(){const prefix=build.value.trim().toLowerCase(),term=query.value.trim().toLowerCase();"
            "for(const section of sections){section.hidden=!section.dataset.build.startsWith(prefix);"
            "for(const row of section.querySelectorAll('tr[data-status]')){"
            "row.hidden=Boolean(status.value&&row.dataset.status!==status.value)||!row.textContent.toLowerCase().includes(term);}}}"
            "build.addEventListener('input',run);status.addEventListener('change',run);query.addEventListener('input',run);"
            "})();</script></body></html>")
