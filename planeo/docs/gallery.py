"""Generate a portable visual index from real captures. No external assets."""
import html
import base64
import sys
from pathlib import Path

root=Path(__file__).resolve().parent.parent/'proof'
shots=[
 ('20','Same terminal context','Herdr places the operator shell below the Kubernetes role in its own worktree.'),
 ('17','Who owns the block?','The role reports readiness and missing image identity. Terminal status is separate from approval.'),
 ('21','Codexy and Architect','Three spaces, named roles and a generated D2 plan. The zoomed pane stays in the Principal’s tab.'),
 ('01','Interview','Collect a problem and an acceptance condition before assigning the work.'),
 ('02','Architecture','Two evidence paths converge in the PR review.'),
 ('03','Archify','Rendered sequence export from the optional pinned Archify CLI.'),
 ('04','Supply chain','One check passes, six checks block release.'),
 ('05','Release evidence','Every missing claim has a next action.'),
 ('06','Human decision','The corrected fixture reaches a human. Acceptance never deploys.'),
 ('22','Security coverage','Review stale or conflicting evidence, then assign a specialist before design.'),
 ('18','FarmFlows in Herdr','Inspect the pasture while the manager’s worktree stays visible.'),
 ('07','Herd records','Rio’s read-only record and a local notebook for field observations.'),
 ('08','Farm briefing','The lead can cite the selected weight, recorded trait and sire.'),
 ('09','Commercial office','Follow one animal through the lot, sale and invoice notebook.'),
 ('19','Rizko in Herdr','A client commission beside the porcelain artist’s own terminal.'),
 ('10','Porcelain studio','Shared benches, sketch wall, commissions and gallery decisions.'),
 ('11','Solo artist','One active operator and a private queue in the rehearsal.'),
 ('12','Generated workspace','An archive prompt creates groups and roles. A proofreader is assigned a mission.'),
 ('13','Herdr discovery','Pinned source links, fit score, flags and a handoff filter.'),
 ('14','Mobile work board','A 390-pixel browser viewport, using the desktop server.'),
 ('15','Mobile atelier','The solo studio on a narrow screen.'),
 ('16','Mobile herd','Animal selection and the scoped connector.')]
standalone=len(sys.argv)>1
target=Path(sys.argv[1]) if standalone else root/'index.html'
header="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Planeo · Field guide</title>
<style>body{margin:auto;max-width:1250px;background:#f6f6ee;color:#123832;padding:4vw;font:16px/1.6 system-ui}h1{font-size:clamp(34px,5vw,64px);line-height:1.1;letter-spacing:-.04em;margin:12px 0}small{letter-spacing:.13em;font-weight:bold;color:#156342}nav{display:flex;flex-wrap:wrap;gap:5px 20px;margin-top:32px}a{color:#136349;text-underline-offset:4px}section{margin:48px 0;padding-top:20px;border-top:1px solid #b4c7b8}h2{margin:5px 0}img{border-radius:12px;display:block;max-width:100%;height:auto;margin:20px auto;box-shadow:0 6px 18px #0a251c1a}</style>
<header id="top"><small>PLANEO   /   HERDR LAB   ·   22 CAPTURES</small><h1>From interview to decision</h1><p>Start with the operator’s shell, then follow one release through review. See how the same desk changes for a farm and a porcelain studio. All records and terminal assignments are synthetic.</p></header>"""
out=[header,'<nav>']
for n,title,_ in shots:out.append(f'<a href="#s{n}">{html.escape(title)}</a>')
out.append('</nav>')
for n,title,desc in shots:
    src,=root.glob(n+'-*.png')
    ref='data:image/png;base64,'+base64.b64encode(src.read_bytes()).decode() if standalone else src.name
    out.append(f'<section id="s{n}"><small>{src.stem.upper()}</small><h2>{html.escape(title)}</h2><p>{html.escape(desc)}</p><img loading="lazy" alt="{html.escape(title)}" src="{ref}"><a href="#top">Back to index</a></section>')
target.write_text('\n'.join(out)+'</html>\n')
