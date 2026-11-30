"""Promote the approved November preview; retain October archives and reading dates."""
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = '2026.11.0'


def write(path, value):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n' if not isinstance(value, str) else value)


def main():
    current = json.loads((ROOT / 'data/release.json').read_text())
    if current['release'] != '2026-10':
        raise SystemExit('Promotion already applied; rebuild with the ordinary release tools.')
    preview = ROOT / 'preview/november/downloads'
    records_bytes = (preview / 'sources.json').read_bytes()
    records = json.loads(records_bytes)
    audit_dir = ROOT / 'november/verification-2026-11-30'
    audit = json.loads((audit_dir / 'reference-verification.json').read_text())
    if not audit['complete'] or audit['blocking_ids'] or audit['database_sha256'] != hashlib.sha256(records_bytes).hexdigest():
        raise SystemExit('Missing complete matching source audit')
    archive = ROOT / 'site/editions/2026-10'
    if archive.exists():
        raise SystemExit('October web archive already exists')
    shutil.copytree(ROOT / 'site', archive, ignore=shutil.ignore_patterns('editions', 'preview'))
    for html in archive.glob('*.html'):
        text = html.read_text().replace('href="/"', 'href="/editions/2026-10/"')
        text = text.replace('https://does-ai-help.github.io/', 'https://does-ai-help.github.io/editions/2026-10/')
        html.write_text(text)
    meta = json.loads((preview / 'release.json').read_text())
    meta.pop('counts', None)
    meta.update(version=VERSION, snapshot=VERSION, archive_name=f'does-ai-help-release-{VERSION}.zip',
                release_status='final', release_label='November 2026', release_date='2026-11-30',
                cutoff='2026-11-30', canonical_url='https://does-ai-help.github.io/',
                article_status='Monthly editorial release; not peer reviewed')
    write('data/release.json', meta)
    (ROOT / 'data/sources.json').write_bytes(records_bytes)
    for name in ['browser-verification.json', 'browser-review-policy.json']:
        shutil.copyfile(preview / name, ROOT / 'data' / name)
    exceptions = json.loads((ROOT / 'data/identity-exceptions.json').read_text())
    policy = json.loads((ROOT / 'november/access-deferrals.json').read_text())
    common = {key: value for key, value in policy.items() if key != 'records'}
    decisions = [{**common, **record} for record in policy['records']]
    write('data/identity-exceptions.json', exceptions + decisions)
    for name in ['reference-verification.json', 'reference-verification.csv', 'reference-verification.md',
                 'access-report.json', 'browser-review-queue.json']:
        shutil.copyfile(audit_dir / name, ROOT / 'build' / name)
    article = (preview / 'article.md').read_text()
    article = article.replace('This November 2026 draft preview has a provisional evidence cutoff of 30 November 2026;',
                              'The November 2026 release covers evidence available through 30 November 2026;')
    article = article.replace('## November preview: what changes', '## November release: what changes')
    article = article.replace('This draft extends the October synthesis', 'This release extends the October synthesis')
    article = article.replace('The provisional evidence cutoff is 30 November 2026. This is a publicly reviewable draft, not the final November release.',
                              'The evidence cutoff and publication date are 30 November 2026.')
    article = article.replace('and detailed appraisals accompany this draft.', 'and detailed appraisals accompany this release.')
    old = 'This preview includes all staged records in the evidence map, while citing selected sources in the synthesis. It distinguishes full-text, selected-section, abstract-only and preview-only inspection. Older access observations are not silently renewed. Monthly browser checks, outstanding full-text follow-ups and final editorial approval remain requirements before a formal November release.'
    new = 'This release includes the appraised November records in the evidence map and cites selected sources in the synthesis. It distinguishes full-text, selected-section, abstract-only and preview-only inspection. Source inspections retain their actual dates and scopes. A complete source-identity audit and the monthly receipt checks support this release; retained access limitations and full-text follow-ups remain explicit. Intake-stage fields preserve provenance rather than defining current release status.'
    if old not in article:
        raise SystemExit('November editorial-status anchor changed')
    article = article.replace(old, new)
    write('manuscript/article.md', article)
    write('manuscript/article-november.md', article)
    summary = (ROOT / 'november/UPDATE-SUMMARY.md').read_text()
    summary = summary.replace('November 2026 Preview: Evidence Update', 'November 2026 Release: Evidence Update')
    first, rest = summary.split('\n\n', 1)
    rest = rest.split('\n\n', 1)[1]
    summary = first + f'\n\nPublished **30 November 2026**, version **{VERSION}**, evidence cutoff **30 November**. November is the default monthly edition. October remains available in the release history.\n\n' + rest
    summary = summary.replace('The preview combines', 'The release combines')
    summary = summary.replace('../manuscript/', 'downloads/appraisals/')
    import re
    summary = re.sub(r'\]\((search-[^()]+\.json)\)', r'](downloads/\1)', summary)
    summary = summary.replace('https://does-ai-help.github.io/preview/november/', 'https://does-ai-help.github.io/')
    summary = summary.replace('Complete editorial approval and deliberate release promotion before replacing October.',
                              'Editorial approval and monthly promotion are complete.')
    summary = summary.replace('Draft citations should identify the preview version and access date; the preview is mutable and is not an immutable release tag.',
                              f'Citations should identify version {VERSION}; its immutable tag is v{VERSION}.')
    write('manuscript/update-summary.md', summary)
    notes = (ROOT / 'november/RELEASE-NOTES.md').read_text().replace('2026.11.0-preview.8', VERSION)
    lines = notes.splitlines()
    lines = [f'**Status:** published monthly release **{VERSION}**, dated **30 November 2026**, with evidence cutoff **30 November**. Approved for publication by the human coauthor.' if line.startswith('**Status:**') else line for line in lines]
    notes = '\n'.join(lines) + '\n'
    notes = notes[:notes.index('## 12. Outstanding Work Before Publication')] + '''## 12. Verification and Continuing Follow-up

The final release retains the complete 407-record source-identity audit, 538-URL access check and monthly receipt validation from 30 November. The four approved contextual records remain visibly unverified; the decision is not manual confirmation and has not been silently extended into December. Prior browser receipts retain their original dates.

Reading limits for abstracts, previews, redacted reports and unavailable underlying data remain explicit. Additional full-text appraisal can strengthen later editions; this release does not claim independent reproduction of experiments, exploits or proofs. Candidate records remain separate from checked citations.

The article, PDF, evidence exports, citation formats, checksums and release archive have been regenerated for the final version. October's release snapshots remain unchanged and its web edition is archived. Release notes are a web companion, not part of the article PDF.

[Read the review](./) · [Browse evidence](bibliography.html) · [Suggest corrections](https://github.com/does-ai-help/does-ai-help.github.io/issues/new/choose)
'''
    write('manuscript/release-notes.md', notes)
    write('CHANGELOG.md', f'# November 2026 Monthly Release\n\nVersion {VERSION}; published 30 November 2026; evidence cutoff 30 November.\n\n407 evidence records, including 178 additions since October; 270 cited sources. The web release notes describe the substantive changes. Four contextual records remain explicitly unverified. October is preserved in the release history.\n\n## Earlier Published History\n\n' + (ROOT / 'CHANGELOG.md').read_text())
    citation = (ROOT / 'CITATION.cff').read_text().replace('2026.10.15', VERSION).replace('2026-10-13', '2026-11-30').replace('October 2026', 'November 2026')
    write('CITATION.cff', citation)
    package = json.loads((ROOT / 'package.json').read_text())
    package['version'] = VERSION
    write('package.json', package)
    lock = json.loads((ROOT / 'package-lock.json').read_text())
    lock['version'] = VERSION
    lock['packages']['']['version'] = VERSION
    write('package-lock.json', lock)
    write('data/release-history.json', [{'release': '2026-10', 'label': 'October 2026', 'version': '2026.10.15',
          'cutoff': '2026-10-13', 'url': 'editions/2026-10/', 'tag': 'v2026.10.15'}])
    download = ROOT / 'site/downloads'
    for file in preview.iterdir():
        if file.is_file() and (file.name.startswith('search-') or file.suffix == '.md' and file.name == 'november-update-summary.md'):
            shutil.copyfile(file, download / file.name)
    shutil.copytree(preview / 'appraisals', download / 'appraisals', dirs_exist_ok=True)
    shutil.copyfile(ROOT / 'november/access-deferrals.json', download / f'does-ai-help-access-deferrals-{VERSION}.json')
    shutil.copyfile(ROOT / 'manuscript/release-notes.md', download / f'does-ai-help-release-notes-{VERSION}.md')
    shutil.copyfile(ROOT / 'manuscript/update-summary.md', download / 'november-update-summary.md')
    # Keep previously public preview downloads reachable, but direct its web pages to the final edition.
    shutil.copytree(ROOT / 'preview/november', ROOT / 'site/preview/november', dirs_exist_ok=True)
    for page in (ROOT / 'site/preview/november').glob('*.html'):
        target = '/' if page.name == 'index.html' else '/' + page.name
        page.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={target}"><title>November release published</title></head><body><p>The November release is published. <a href="{target}">Continue to the monthly edition</a>.</p></body></html>\n')
    print(f'Promoted {VERSION}: {len(records)} records; October web edition archived.')


if __name__ == '__main__':
    main()
