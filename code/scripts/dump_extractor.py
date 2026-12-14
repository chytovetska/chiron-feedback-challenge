"""Dump router + extractor output of all cases into labels_draft.md (for manual labeling)
and labels_template.json (fill in decision for each item, fix stance/items if needed)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.store import load_index, out_root, step_path  # noqa: E402


def main(mode: str = "extractor") -> None:
    md, template = ["# Labels draft (router + extractor output)\n"], {}
    for c in load_index():
        cid = c["id"]
        rp, ep = step_path(mode, cid, "router"), step_path(mode, cid, "extractor")
        if not rp.exists():
            md.append(f"## {cid}\n_no router output_\n")
            continue
        r = json.loads(rp.read_text(encoding="utf-8"))
        items = json.loads(ep.read_text(encoding="utf-8"))["items"] if ep.exists() else []
        md.append(f"## {cid} · stance: `{r['teacher_stance']}`\n")
        md.append("> " + r["feedback"].replace("\n", "\n> ") + "\n")
        for it in items:
            md.append(f"{it['n']}. {it['request']}  \n   sections: {', '.join(it['sections']) or '-'}  \n"
                      f"   quote: «{it['teacher_quote']}»  \n   decision: ____\n")
        md.append("")
        template[cid] = {"teacher_stance": r["teacher_stance"],
                         "items": [{"request": it["request"], "decision": ""} for it in items]}
    (out_root() / "labels_draft.md").write_text("\n".join(md), encoding="utf-8")
    (out_root() / "labels_template.json").write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote labels_draft.md, labels_template.json ({len(template)} cases)")


if __name__ == "__main__":
    main(*sys.argv[1:])
