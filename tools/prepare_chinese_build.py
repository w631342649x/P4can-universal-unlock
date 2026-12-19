"""Create a fresh isolated sketch and embed the Chinese dashboard there."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def inject_tlssc_nr_panel(page, fragment):
    """Insert the TLSSC no-restart panel into the upstream Chinese dashboard.

    The upstream page is left untouched; the row, panel and script live in the
    fragment file, separated by '##NAME##' marker lines.
    """
    html = page.read_text(encoding='utf-8')
    if 'id="panelTlsscNr"' in html:
        raise SystemExit('TLSSC no-restart panel is already present')
    parts, name = {}, None
    for line in fragment.read_text(encoding='utf-8').splitlines(keepends=True):
        if line.startswith('##') and line.rstrip().endswith('##'):
            name = line.strip()
            parts[name] = ''
        elif name:
            parts[name] += line
    anchors = {
        # (anchor text, where the fragment goes: before the anchor, right after
        #  the anchor, or after the line that contains the anchor)
        '##ROW##': ('<div class="listrow clickable" data-panel="panelOta">', 'before'),
        '##PANEL##': ('</section></div></section>', 'replace'),  # placeholder, set below
        '##JS##': ("$('chinaRestore').onchange=()=>changeServiceSettings(false);", 'after-line'),
        '##POLL##': ("pollDue('serviceSettings',800,fetchServiceSettings,now,force);", 'after-line'),
    }
    # The service-mode panel ends with this unique sentence; the no-restart panel
    # is inserted directly behind it, on the same long line.
    tail = html[html.index('<section class="panel" id="panelServiceMode">'):]
    end = tail.index('</section></div></section>') + len('</section></div></section>')
    service_panel = tail[:end]
    service_end = next(service_panel[-n:] for n in (24, 40, 60, 80, 120, 200) if html.count(service_panel[-n:]) == 1)
    anchors['##PANEL##'] = (service_end, 'after-anchor')
    parts = {k: v.lstrip('\n') for k, v in parts.items()}
    for key, (anchor, where) in anchors.items():
        if html.count(anchor) != 1:
            raise SystemExit(f'Cannot inject {key}: anchor found {html.count(anchor)} times')
        at = html.index(anchor)
        if where == 'before':
            html = html[:at] + parts[key] + html[at:]
        elif where == 'after-anchor':
            html = html[:at + len(anchor)] + parts[key] + html[at + len(anchor):]
        else:
            at = html.index('\n', at) + 1 if '\n' in html[at:] else len(html)
            html = html[:at] + parts[key] + html[at:]
    # The upstream Chinese page still carries three English sentences in
    # renderSettingsLite(); they overwrite the Chinese descriptions whenever the
    # Settings page refreshes. Swap them for the Chinese wording used elsewhere
    # on the same page.
    for english, chinese in (
        ('"Trigger turn signal automatically in NOA"', '"在 NOA 变道时自动触发转向灯"'),
        ('"View the current Summon session and status."', '"查看当前召唤会话和状态。"'),
        ('"Off-Highway lane change"', '"非高速道路变道"'),
    ):
        if html.count(english) != 1:
            raise SystemExit(f'Cannot fix untranslated text: {english} found {html.count(english)} times')
        html = html.replace(english, chinese)
    page.write_text(html, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    chinese = project / 'zh-CN/dashboard_source.zh-CN.html'
    if not chinese.is_file():
        raise SystemExit(f'Missing Chinese dashboard: {chinese}')
    sketches = list(project.glob('*.ino'))
    if len(sketches) != 1:
        raise SystemExit('Expected exactly one root .ino file')
    excluded = {args.output_root.resolve(), (project / 'Final-Build').resolve()}

    def ignore(directory, names):
        return [name for name in names if name in {
            '.git', 'build', 'build_variants', 'Final-Build', '__pycache__', '.pio'
        } or (Path(directory) / name).resolve() in excluded]

    args.destination.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='zh-CN-', dir=args.destination.resolve()))
    sketch = work / sketches[0].stem
    shutil.copytree(project, sketch, ignore=ignore)
    shutil.copyfile(chinese, sketch / 'dashboard_source.html')
    inject_tlssc_nr_panel(sketch / 'dashboard_source.html', project / 'zh-CN/tlssc_nr_panel.zh-CN.html')
    subprocess.run([sys.executable, str(sketch / 'tools/build_dashboard.py')],
                   check=True, stdout=subprocess.DEVNULL)
    print(sketch)


if __name__ == '__main__':
    main()
