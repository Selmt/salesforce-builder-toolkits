/**
 * Pilot portal: a small single-page site over the Google Docs in one Drive folder.
 * Runs as the viewer, so Drive sharing stays the access control.
 */
var FOLDER_ID = '<DRIVE_FOLDER_ID>'; // Drive folder with the documents
var DOC_MIME = 'application/vnd.google-apps.document';
var SITE_TITLE = 'Pilot documents';
var SITE_SUBTITLE = 'Guides, results and decisions';

// First matching rule wins. Edit to group documents on the home page.
var GROUPS = [
  { name: 'Start here', test: /Overview Pack/i },
  { name: 'Results and decisions', test: /Evaluation|Charter|Claims|Gaps/i },
  { name: 'Test and use', test: /Test Guide|Tester|Navigation/i },
  { name: 'Setup and reference', test: /.*/ }
];

function doGet() {
  return HtmlService.createTemplateFromFile('index').evaluate()
    .setTitle(SITE_TITLE)
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function getSite() {
  var docs = [];
  var files = DriveApp.getFolderById(FOLDER_ID).getFilesByType(DOC_MIME);
  while (files.hasNext()) {
    var f = files.next();
    var name = f.getName();
    var g = 0;
    for (var i = 0; i < GROUPS.length; i++) { if (GROUPS[i].test.test(name)) { g = i; break; } }
    docs.push({
      id: f.getId(),
      title: name.replace(/^CX Hub Knowledge Pilot\s*-\s*/i, '').replace(/^Sonova CX Hub\s*-\s*/i, ''),
      full: name,
      group: GROUPS[g].name,
      groupIndex: g,
      updated: Utilities.formatDate(f.getLastUpdated(), 'Europe/Zurich', 'd MMM yyyy'),
      url: f.getUrl()
    });
  }
  docs.sort(function (a, b) { return a.groupIndex - b.groupIndex || a.title.localeCompare(b.title); });
  return { title: SITE_TITLE, subtitle: SITE_SUBTITLE, groups: GROUPS.map(function (g) { return g.name; }), docs: docs };
}

function getDocHtml(id) {
  var ok = getSite().docs.filter(function (d) { return d.id === id; })[0];
  if (!ok) throw new Error('Document is not in the pilot folder.');
  var token = ScriptApp.getOAuthToken();
  var res = UrlFetchApp.fetch('https://www.googleapis.com/drive/v3/files/' + id + '/export?mimeType=text/html',
    { headers: { Authorization: 'Bearer ' + token }, muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) throw new Error('Could not load the document (' + res.getResponseCode() + ').');
  var html = res.getContentText();
  var m = html.match(/<body[^>]*>([\s\S]*)<\/body>/i);
  html = m ? m[1] : html;
  html = html
    .replace(/<style[\s\S]*?<\/style>/gi, '')
    .replace(/<script[\s\S]*?<\/script>/gi, '')
    .replace(/\sstyle="[^"]*"/gi, '')
    .replace(/\sclass="[^"]*"/gi, '')
    .replace(/<span>\s*<\/span>/gi, '')
    .replace(/href="https:\/\/www\.google\.com\/url\?q=([^"&]+)[^"]*"/gi, function (s, u) {
      return 'target="_blank" rel="noopener" href="' + decodeURIComponent(u) + '"';
    });
  html = inlineImages_(html, token);
  return { title: ok.title, updated: ok.updated, url: ok.url, html: html };
}

// Doc images are not public; fetch them with the viewer's token and inline them.
function inlineImages_(html, token) {
  var count = 0;
  return html.replace(/<img([^>]*?)src="([^"]+)"([^>]*)>/gi, function (all, a, src, b) {
    if (count >= 12 || src.indexOf('data:') === 0) return all;
    count++;
    try {
      var r = UrlFetchApp.fetch(src, { headers: { Authorization: 'Bearer ' + token }, muteHttpExceptions: true });
      if (r.getResponseCode() !== 200) return '';
      var blob = r.getBlob();
      return '<img' + a + 'src="data:' + blob.getContentType() + ';base64,' + Utilities.base64Encode(blob.getBytes()) + '"' + b + '>';
    } catch (e) { return ''; }
  });
}
