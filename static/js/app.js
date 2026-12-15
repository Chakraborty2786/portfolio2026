let isAdmin = false;
let profileData = {};
let sectionsData = [];

document.addEventListener("DOMContentLoaded", async () => {
  document.getElementById("yearSpan").textContent = new Date().getFullYear();
  setupTheme();
  bindEvents();
  await refreshAuth();
  await loadProfile();
  await loadSections();
});

function setupTheme() {
  const saved = localStorage.getItem("theme") || "light";
  document.documentElement.setAttribute("data-bs-theme", saved);
  syncThemeIcon(saved);

  document.getElementById("themeBtn").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-bs-theme") === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-bs-theme", next);
    localStorage.setItem("theme", next);
    syncThemeIcon(next);
  });
}

function syncThemeIcon(theme) {
  document.getElementById("themeIcon").className =
    theme === "dark" ? "bi bi-sun text-warning" : "bi bi-moon-stars";
}

async function refreshAuth() {
  const res = await fetch("/api/auth/status");
  const data = await res.json();
  isAdmin = Boolean(data.is_admin);
  document.getElementById("adminBar").classList.toggle("d-none", !isAdmin);
  document.getElementById("loginOpenBtn").classList.toggle("d-none", isAdmin);
  document.getElementById("logoutBtn").classList.toggle("d-none", !isAdmin);
}

function switchAuthMode(resetMode) {
  document.getElementById("loginForm").classList.toggle("d-none", resetMode);
  document.getElementById("resetForm").classList.toggle("d-none", !resetMode);
  document.getElementById("authTitle").textContent = resetMode ? "Reset Admin Password" : "Admin Sign In";
}

async function sendOtp() {
  const email = document.getElementById("resetEmail").value;
  const msg = document.getElementById("resetMsg");
  msg.className = "small mb-2 text-primary";
  msg.textContent = "Requesting OTP...";

  const res = await fetch("/api/auth/request-reset", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  const data = await res.json();
  msg.className = res.ok ? "small mb-2 text-success" : "small mb-2 text-danger";
  msg.textContent = data.message || data.error;
}

async function loadProfile() {
  const res = await fetch("/api/profile");
  profileData = await res.json();

  const name = profileData.full_name || "Rahul Chakraborty";
  document.getElementById("navName").textContent = name;
  document.getElementById("heroName").textContent = name;
  document.getElementById("footerName").textContent = name;
  document.getElementById("heroHeadline").textContent = profileData.headline || "";
  document.getElementById("heroBio").textContent = profileData.bio || "";
  document.getElementById("heroLocation").textContent = profileData.location || "";

  if (profileData.avatar_data_url) {
    document.getElementById("avatarImg").src = profileData.avatar_data_url;
  }

  document.getElementById("downloadCvBtn").classList.toggle("d-none", !profileData.has_cv);

  const li = document.getElementById("linkedinBtn");
  li.href = profileData.linkedin_url || "#";
  li.classList.toggle("d-none", !profileData.linkedin_url);

  const gh = document.getElementById("githubBtn");
  gh.href = profileData.github_url || "#";
  gh.classList.toggle("d-none", !profileData.github_url);

  document.getElementById("interestBadges").innerHTML = (profileData.research_interests || [])
    .map((t) => `<span class="badge text-bg-light border fw-normal px-3 py-2">${esc(t)}</span>`)
    .join("");
}

async function downloadCv() {
  const res = await fetch("/api/profile/cv");
  if (!res.ok) return;
  const data = await res.json();
  const a = document.createElement("a");
  a.href = data.data_url;
  a.download = data.filename || "CV.pdf";
  a.click();
}

async function loadSections() {
  const res = await fetch("/api/sections");
  sectionsData = await res.json();
  renderSections();
}

function renderSections() {
  const nav = document.getElementById("dynamicNav");
  nav.innerHTML = sectionsData
    .map((s) => `<li class="nav-item"><a class="nav-link small" href="#sec-${s.id}">${esc(s.title)}</a></li>`)
    .join("");

  const root = document.getElementById("sectionsRoot");
  root.innerHTML = sectionsData
    .map(
      (sec) => `
      <section id="sec-${sec.id}" class="mb-5">
        <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3 section-heading">
          <div>
            <h2 class="h5 fw-bold mb-1">
              <i class="bi ${esc(sec.icon_class)} text-primary me-2"></i>${esc(sec.title)}
            </h2>
            ${sec.subtitle ? `<p class="text-body-secondary small mb-0">${esc(sec.subtitle)}</p>` : ""}
          </div>
          ${
            isAdmin
              ? `<div class="btn-group btn-group-sm">
                  <button class="btn btn-outline-primary" type="button" onclick="openSubModal(${sec.id})">
                    <i class="bi bi-plus"></i> Add Item
                  </button>
                  <button class="btn btn-outline-secondary" type="button" onclick="openProofModal(${sec.id}, null)">
                    <i class="bi bi-paperclip"></i> Proof
                  </button>
                  <button class="btn btn-outline-secondary" type="button" onclick="openSectionModal(${sec.id})">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button class="btn btn-outline-danger" type="button" onclick="deleteSection(${sec.id})">
                    <i class="bi bi-trash"></i>
                  </button>
                </div>`
              : ""
          }
        </div>

        <div class="mb-3">${renderProofs(sec.documents)}</div>

        <div class="row g-3">
          ${
            sec.subsections.length
              ? sec.subsections
                  .map(
                    (sub) => `
                    <div class="col-12">
                      <div class="card entry-card">
                        <div class="card-body p-4">
                          <div class="d-flex justify-content-between align-items-start gap-3">
                            <div class="d-flex gap-3">
                              ${
                                sub.logo_data_url
                                  ? `<img src="${sub.logo_data_url}" alt="Logo" class="entry-logo flex-shrink-0" />`
                                  : ""
                              }
                              <div>
                                <h3 class="h6 fw-bold mb-1">${esc(sub.title)}</h3>
                                <div class="small text-primary fw-medium">
                                  ${esc(sub.organization || "")}
                                  ${sub.location ? `<span class="text-body-secondary"> &middot; ${esc(sub.location)}</span>` : ""}
                                </div>
                                ${
                                  sub.date_range
                                    ? `<div class="badge text-bg-secondary-subtle text-body-secondary fw-normal mt-1">${esc(sub.date_range)}</div>`
                                    : ""
                                }
                              </div>
                            </div>
                            ${
                              isAdmin
                                ? `<div class="btn-group btn-group-sm">
                                    <button class="btn btn-outline-secondary" type="button" onclick="openProofModal(null, ${sub.id})" title="Attach Proof">
                                      <i class="bi bi-paperclip"></i>
                                    </button>
                                    <button class="btn btn-outline-secondary" type="button" onclick="openSubModal(${sec.id}, ${sub.id})" title="Edit">
                                      <i class="bi bi-pencil"></i>
                                    </button>
                                    <button class="btn btn-outline-danger" type="button" onclick="deleteSub(${sub.id})" title="Delete">
                                      <i class="bi bi-trash"></i>
                                    </button>
                                  </div>`
                                : ""
                            }
                          </div>
                          ${
                            sub.description
                              ? `<p class="small text-body-secondary mt-2 mb-2">${esc(sub.description)}</p>`
                              : ""
                          }
                          <div class="d-flex flex-wrap align-items-center gap-2 mt-2">
                            ${
                              sub.external_link
                                ? `<a href="${esc(sub.external_link)}" target="_blank" rel="noopener" class="btn btn-sm btn-outline-primary">
                                    <i class="bi bi-box-arrow-up-right"></i> Link
                                  </a>`
                                : ""
                            }
                            ${renderProofs(sub.documents)}
                          </div>
                        </div>
                      </div>
                    </div>`
                  )
                  .join("")
              : `<div class="col-12"><p class="text-body-secondary small fst-italic">No entries yet.</p></div>`
          }
        </div>
      </section>`
    )
    .join("");
}

function renderProofs(docs) {
  if (!docs || !docs.length) return "";
  return docs
    .map(
      (d) => `
      <span class="badge text-bg-info-subtle text-info-emphasis border px-2 py-2 d-inline-flex align-items-center gap-1 proof-chip">
        <span onclick="openViewer(${d.id})">
          <i class="bi ${d.file_kind === "pdf" ? "bi-file-earmark-pdf text-danger" : "bi-image text-primary"}"></i>
          ${esc(d.title)}
        </span>
        ${
          isAdmin
            ? `<i class="bi bi-x-circle-fill text-danger ms-1" onclick="deleteProof(${d.id})"></i>`
            : ""
        }
      </span>`
    )
    .join(" ");
}

function openViewer(docId) {
  let doc = null;
  for (const s of sectionsData) {
    doc = s.documents.find((x) => x.id === docId);
    if (doc) break;
    for (const sub of s.subsections) {
      doc = sub.documents.find((x) => x.id === docId);
      if (doc) break;
    }
    if (doc) break;
  }
  if (!doc) return;

  document.getElementById("viewerTitle").textContent = doc.title;
  const body = document.getElementById("viewerBody");
  if (doc.file_kind === "pdf") {
    body.innerHTML = `<iframe src="${doc.data_url}" width="100%" height="620px" style="border:0;"></iframe>`;
  } else {
    body.innerHTML = `<img src="${doc.data_url}" alt="${esc(doc.title)}" class="img-fluid p-3" style="max-height:72vh;" />`;
  }
  new bootstrap.Modal(document.getElementById("viewerModal")).show();
}

function openProfileModal() {
  document.getElementById("pName").value = profileData.full_name || "";
  document.getElementById("pLocation").value = profileData.location || "";
  document.getElementById("pHeadline").value = profileData.headline || "";
  document.getElementById("pBio").value = profileData.bio || "";
  document.getElementById("pInterests").value = (profileData.research_interests || []).join(", ");
  document.getElementById("pEmail").value = profileData.email || "";
  document.getElementById("pLinkedin").value = profileData.linkedin_url || "";
  document.getElementById("pGithub").value = profileData.github_url || "";
  new bootstrap.Modal(document.getElementById("profileModal")).show();
}

function openSectionModal(secId = null) {
  document.getElementById("sectionForm").reset();
  document.getElementById("secId").value = secId || "";
  if (secId) {
    const s = sectionsData.find((x) => x.id === secId);
    document.getElementById("sectionModalTitle").textContent = "Edit Section";
    document.getElementById("secTitle").value = s.title;
    document.getElementById("secSubtitle").value = s.subtitle || "";
    document.getElementById("secIcon").value = s.icon_class || "bi-folder2-open";
    document.getElementById("secOrder").value = s.display_order || 0;
  } else {
    document.getElementById("sectionModalTitle").textContent = "Add Section";
  }
  new bootstrap.Modal(document.getElementById("sectionModal")).show();
}

function openSubModal(sectionId, subId = null) {
  document.getElementById("subsectionForm").reset();
  document.getElementById("subSectionId").value = sectionId;
  document.getElementById("subId").value = subId || "";
  if (subId) {
    const s = sectionsData.find((x) => x.id === sectionId);
    const sub = s.subsections.find((x) => x.id === subId);
    document.getElementById("subModalTitle").textContent = "Edit Entry";
    document.getElementById("subTitle").value = sub.title;
    document.getElementById("subDate").value = sub.date_range || "";
    document.getElementById("subOrg").value = sub.organization || "";
    document.getElementById("subLocation").value = sub.location || "";
    document.getElementById("subDesc").value = sub.description || "";
    document.getElementById("subLink").value = sub.external_link || "";
    document.getElementById("subOrder").value = sub.display_order || 0;
  } else {
    document.getElementById("subModalTitle").textContent = "Add Entry";
  }
  new bootstrap.Modal(document.getElementById("subsectionModal")).show();
}

function openProofModal(sectionId, subsectionId) {
  document.getElementById("proofForm").reset();
  document.getElementById("proofSectionId").value = sectionId || "";
  document.getElementById("proofSubsectionId").value = subsectionId || "";
  new bootstrap.Modal(document.getElementById("proofModal")).show();
}

async function deleteSection(id) {
  if (!confirm("Delete this section and all its entries?")) return;
  await fetch(`/api/sections/${id}`, { method: "DELETE" });
  await loadSections();
}

async function deleteSub(id) {
  if (!confirm("Delete this entry?")) return;
  await fetch(`/api/subsections/${id}`, { method: "DELETE" });
  await loadSections();
}

async function deleteProof(id) {
  if (!confirm("Delete this proof document?")) return;
  await fetch(`/api/documents/${id}`, { method: "DELETE" });
  await loadSections();
}

function bindEvents() {
  document.getElementById("logoutBtn").addEventListener("click", async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    await refreshAuth();
    renderSections();
  });

  document.getElementById("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: document.getElementById("loginEmail").value,
        password: document.getElementById("loginPassword").value,
      }),
    });
    const data = await res.json();
    if (res.ok) {
      bootstrap.Modal.getInstance(document.getElementById("authModal")).hide();
      document.getElementById("loginMsg").textContent = "";
      await refreshAuth();
      renderSections();
    } else {
      document.getElementById("loginMsg").textContent = data.error || "Sign in failed";
    }
  });

  document.getElementById("resetForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/auth/reset-password", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: document.getElementById("resetEmail").value,
        otp: document.getElementById("resetOtp").value,
        new_password: document.getElementById("resetPassword").value,
      }),
    });
    const data = await res.json();
    const msg = document.getElementById("resetMsg");
    msg.className = res.ok ? "small mb-2 text-success" : "small mb-2 text-danger";
    msg.textContent = data.message || data.error;
    if (res.ok) setTimeout(() => switchAuthMode(false), 1200);
  });

  document.getElementById("profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/profile", { method: "PUT", body: new FormData(e.target) });
    const data = await res.json();
    if (res.ok) {
      bootstrap.Modal.getInstance(document.getElementById("profileModal")).hide();
      await loadProfile();
    } else {
      alert(data.error || "Could not update profile");
    }
  });

  document.getElementById("sectionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("secId").value;
    const payload = {
      title: document.getElementById("secTitle").value,
      subtitle: document.getElementById("secSubtitle").value,
      icon_class: document.getElementById("secIcon").value,
      display_order: document.getElementById("secOrder").value,
    };
    const res = await fetch(id ? `/api/sections/${id}` : "/api/sections", {
      method: id ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      bootstrap.Modal.getInstance(document.getElementById("sectionModal")).hide();
      await loadSections();
    }
  });

  document.getElementById("subsectionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("subId").value;
    const res = await fetch(id ? `/api/subsections/${id}` : "/api/subsections", {
      method: id ? "PUT" : "POST",
      body: new FormData(e.target),
    });
    const data = await res.json();
    if (res.ok) {
      bootstrap.Modal.getInstance(document.getElementById("subsectionModal")).hide();
      await loadSections();
    } else {
      alert(data.error || "Could not save entry");
    }
  });

  document.getElementById("proofForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/documents", { method: "POST", body: new FormData(e.target) });
    const data = await res.json();
    if (res.ok) {
      bootstrap.Modal.getInstance(document.getElementById("proofModal")).hide();
      await loadSections();
    } else {
      alert(data.error || "Could not upload proof");
    }
  });

  document.getElementById("contactForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("cSubmit");
    const status = document.getElementById("cStatus");
    btn.disabled = true;
    status.className = "small text-primary";
    status.textContent = "Sending...";

    const res = await fetch("/api/contact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: document.getElementById("cName").value,
        email: document.getElementById("cEmail").value,
        subject: document.getElementById("cSubject").value,
        message: document.getElementById("cMessage").value,
      }),
    });
    const data = await res.json();
    btn.disabled = false;
    status.className = res.ok ? "small text-success" : "small text-danger";
    status.textContent = data.message || data.error;
    if (res.ok) e.target.reset();
  });
}

function esc(str) {
  if (!str) return "";
  return String(str).replace(/[&<>"']/g, (m) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[m]));
}
