/**
 * Pilot documents portal.
 * Lists the Google Docs in one Drive folder and shows each as a web page.
 * Runs as the viewer, so a user only sees what the folder is shared with them.
 */
var FOLDER_ID = '<DRIVE_FOLDER_ID>'; // Drive folder with the documents
var DOC_MIME = 'application/vnd.google-apps.document';

function doGet(e) {
  var id = e && e.parameter && e.parameter.doc;
  if (id) return renderDoc_(id);
  return renderIndex_();
}

function listDocs_() {
  var docs = [];
  var files = DriveApp.getFolderById(FOLDER_ID).getFilesByType(DOC_MIME);
  while (files.hasNext()) {
    var f = files.next();
    docs.push({ id: f.getId(), name: f.getName(), updated: f.getLastUpdated() });
  }
  docs.sort(function (a, b) { return a.name.localeCompare(b.name); });
  return docs;
}

function renderIndex_() {
  var t = HtmlService.createTemplateFromFile('index');
  t.docs = listDocs_();
  t.base = ScriptApp.getService().getUrl();
  return t.evaluate()
    .setTitle('Pilot documents')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function renderDoc_(id) {
  var allowed = listDocs_().filter(function (d) { return d.id === id; })[0];
  if (!allowed) return HtmlService.createHtmlOutput('Document not found in the pilot folder.');
  var url = 'https://www.googleapis.com/drive/v3/files/' + id + '/export?mimeType=text/html';
  var res = UrlFetchApp.fetch(url, {
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() },
    muteHttpExceptions: true
  });
  if (res.getResponseCode() !== 200) {
    return HtmlService.createHtmlOutput('Could not load the document (' + res.getResponseCode() + ').');
  }
  var back = '<p style="font:14px Arial"><a href="' + ScriptApp.getService().getUrl() + '" target="_top">Back to all pilot documents</a></p>';
  var html = res.getContentText().replace(/<body([^>]*)>/i, '<body$1>' + back);
  return HtmlService.createHtmlOutput(html).setTitle(allowed.name);
}
