(function () {
  "use strict";
  var id = new URLSearchParams(location.search).get("id") || "";
  var lead = document.getElementById("o-lead"), title = document.getElementById("o-title"), box = document.getElementById("o-files");
  if (!/^cs_[A-Za-z0-9_]+$/.test(id)) { title.textContent = "Order page"; lead.textContent = "This link is missing its order code. Use the link from the page you saw after paying, or reply to your Stripe receipt."; return; }
  crypto.subtle.digest("SHA-256", new TextEncoder().encode(id)).then(function (buf) {
    var h = Array.prototype.map.call(new Uint8Array(buf), function (b) { return ("0" + b.toString(16)).slice(-2); }).join("").slice(0, 32);
    return fetch("d/" + h + ".json", { cache: "no-store" });
  }).then(function (r) {
    if (!r.ok) { lead.textContent = "We've got your order and we're writing your files. They'll appear on this page within 24 hours of payment; you don't need to do anything else."; return; }
    return r.json().then(function (o) {
      if (o.repo) title.textContent = "Your files for " + o.repo;
      lead.textContent = o.note || "Here are your files. Copy them into the root of your repo and commit.";
      (o.files || []).forEach(function (f) {
        var h3 = document.createElement("h2"); h3.textContent = f.name; box.appendChild(h3);
        var ta = document.createElement("textarea"); ta.value = f.content; ta.readOnly = true; box.appendChild(ta);
        var b = document.createElement("a"); b.className = "btn sm"; b.textContent = "Download " + f.name.split("/").pop();
        b.href = URL.createObjectURL(new Blob([f.content], { type: "text/plain" })); b.download = f.name.split("/").pop();
        var row = document.createElement("div"); row.className = "row"; row.appendChild(b); box.appendChild(row);
      });
    });
  }).catch(function () { lead.textContent = "We couldn't load your order just now. Refresh in a minute; if it keeps failing, reply to your Stripe receipt."; });
})();
