/*
 * Salesforce Personalization sitemap template (Data 360 Website connector).
 * Replace every <PLACEHOLDER>. Every field sent here must exist in the connector schema
 * for that eventType, otherwise Data 360 drops it silently.
 */
SalesforceInteractions.init({
  // CMP integration (OneTrust shown). Tracking is opt-out until the CMP says otherwise.
  consents: new Promise((resolve) => {
    const TRACKING_GROUPS = [",C0002,", ",C0003,"]; // <CMP_GROUPS>
    const read = () => {
      const groups = window.OnetrustActiveGroups || window.OptanonActiveGroups || "";
      const optIn = TRACKING_GROUPS.some((g) => groups.includes(g));
      return [{
        provider: "OneTrust",
        purpose: SalesforceInteractions.ConsentPurpose.Tracking,
        status: optIn ? SalesforceInteractions.ConsentStatus.OptIn : SalesforceInteractions.ConsentStatus.OptOut,
      }];
    };
    if (window.OnetrustActiveGroups || window.OptanonActiveGroups) return resolve(read());
    window.addEventListener("OneTrustLoaded", () => resolve(read()), { once: true });
    window.addEventListener("OptanonLoaded", () => resolve(read()), { once: true });
    window.addEventListener("OneTrustGroupsUpdated", () => SalesforceInteractions.updateConsents(read()));
    setTimeout(() => resolve(read()), 5000);
  }),
}).then(() => {
  // SalesforceInteractions.setLoggingLevel("DEBUG"); // build phase only

  /* ---------- value hygiene ---------- */
  const decoder = document.createElement("textarea");
  const clean = (value) => {
    if (value === undefined || value === null) return null;
    decoder.innerHTML = String(value);
    const text = decoder.value.replace(/\s+/g, " ").trim();
    return !text || / not set$/.test(text) ? null : text;
  };
  const SITE_TITLE_SUFFIX = /\s*\|\s*<SITE NAME>\s*$/;
  const pageTitle = () =>
    clean(document.querySelector("main h1, h1")?.innerText) ||
    clean(document.title.replace(SITE_TITLE_SUFFIX, "")) ||
    clean(decodeURIComponent(window.location.pathname.replace(/\/$/, "").split("/").pop() || "")
      .replace(/-/g, " ").replace(/^./, (c) => c.toUpperCase()));

  /* ---------- data layer readers (adapt to the site's data layer) ---------- */
  const findInDataLayer = (predicate, fromEnd = false) => {
    const dl = window.dataLayer || [];
    const items = fromEnd ? [...dl].reverse() : dl;
    return items.find(predicate);
  };
  const getPageData = () => findInDataLayer((e) => e["<CONTENT_ID_KEY>"] || e.pageName);
  const getUserData = () => findInDataLayer((e) => e["<USER_OBJECT_KEY>"] !== undefined);
  const getTaxonomy = () => findInDataLayer((e) => e.event === "<TAXONOMY_EVENT>", true)?.siteInformation;

  const taxonomyFields = () => ({
    brandName: () => clean(getTaxonomy()?.brand_name),
    businessArea: () => clean(getTaxonomy()?.business_area),
    businessCategory: () => clean(getTaxonomy()?.business_category),
    businessSegment: () => clean(getTaxonomy()?.business_segment),
  });
  // schema field -> data layer key
  const CONTENT_KEYS = {
    contentId: "<articleId>", contentName: "<articleName>", contentType: "<articleType>",
    contentFormat: "<format key>", contentCategory: "<articleCategory>",
    contentDescription: "<articleDescription>", contentVideoUrl: "<articleVideoUrl>",
    contentDocumentUrl: "<articleDocumentUrl>", contentAudioUrl: "<articleMp3Url>",
    contentImageUrl: "<articleImageUrl>",
  };
  const contentFields = () =>
    Object.fromEntries(Object.entries(CONTENT_KEYS).map(([field, key]) => [field, () => clean(getPageData()?.[key])]));

  /* ---------- senders ---------- */
  const resolve = (fields) => Object.fromEntries(Object.entries(fields).map(([k, fn]) => [k, fn()]));

  // Actions ride on the content event type; the interaction name carries the action. No pageView.
  const sendContentAction = (action) =>
    SalesforceInteractions.sendEvent({
      interaction: { name: action, eventType: "contentEngagement", ...resolve(contentFields()), ...resolve(taxonomyFields()) },
    });

  const sendWebsiteEngagement = (name) =>
    SalesforceInteractions.sendEvent({ interaction: { name, eventType: "websiteEngagement" } });

  const toText = (v) => (Array.isArray(v) ? v.join(",") : v ? String(v).trim() : "");
  const IDENTITY_FIELDS = ["email", "firstName", "lastName", "phoneNumber", "profession", "primarySpecialty",
    "areasOfInterest", "typesOfContent"];
  const sendIdentity = (profile) => {
    const attributes = { eventType: "identity", isAnonymous: "0" };
    IDENTITY_FIELDS.forEach((f) => { const v = toText(profile[f]); if (v) attributes[f] = v; });
    SalesforceInteractions.sendEvent({ user: { attributes } });
  };

  // IDName / IDType must equal the identity-resolution party identification rule.
  const sendPartyIdentification = (userId) => {
    if (!userId) return;
    SalesforceInteractions.sendEvent({
      user: { attributes: { eventType: "partyIdentification", IDName: "<ID NAME>", IDType: "Person Identifier", userId } },
    });
  };

  /* Logged-in user: once per session per id, and again right after login to attach the email. */
  const sendLoginIdentity = () => {
    const user = getUserData()?.["<USER_OBJECT_KEY>"];
    const userId = user?.["<USER_ID_KEY>"];
    if (!userId) return;
    const loginEmail = sessionStorage.getItem("sfLoginEmail");
    if (!loginEmail && sessionStorage.getItem("sfIdentitySent") === userId) return;
    if (loginEmail) {
      sendWebsiteEngagement("Login Successful");
      sessionStorage.removeItem("sfLoginEmail");
    }
    sendIdentity({ email: loginEmail, firstName: user["<FIRST_NAME_KEY>"], lastName: user["<LAST_NAME_KEY>"] });
    sendPartyIdentification(userId);
    sessionStorage.setItem("sfIdentitySent", userId);
  };

  /* An isMatch promise must always settle, or later page types and the default never run. */
  const elementWithin = (selector, ms = 1500) =>
    new Promise((done) => {
      if (document.querySelector(selector)) return done(true);
      const timeout = setTimeout(() => done(false), ms);
      SalesforceInteractions.DisplayUtils.pageElementLoaded(selector, "html")
        .then(() => { clearTimeout(timeout); done(true); })
        .catch(() => { clearTimeout(timeout); done(false); });
    });

  const config = {
    global: {},
    pageTypeDefault: {
      name: "default",
      interaction: {
        name: "Page Visit",
        eventType: "websiteEngagement",
        pageName: () => clean(getPageData()?.pageName) || pageTitle(),
        pageType: () => clean(getPageData()?.pageType)?.toLowerCase(),
      },
    },
    pageTypes: [
      {
        name: "Home_Page",
        isMatch: () => window.location.pathname === "/",
        contentZones: [{ name: "<Zone_Name>", selector: "<css>" }],
        interaction: { name: "Home Page Visit", eventType: "websiteEngagement", pageName: () => "Home" },
      },
      {
        name: "Login_Page",
        isMatch: () => /\/login/.test(window.location.pathname),
        interaction: { name: "Login Page Visit", eventType: "websiteEngagement" },
        listeners: [
          SalesforceInteractions.listener("submit", "<login form>", () => {
            const email = SalesforceInteractions.cashDom("<email input>").val();
            if (email) sessionStorage.setItem("sfLoginEmail", email);
            sendWebsiteEngagement("Login Initiated");
          }),
        ],
      },
      {
        name: "Registration_Page",
        isMatch: () => /\/register/.test(window.location.pathname),
        interaction: { name: "Registration Page Visit", eventType: "websiteEngagement" },
        listeners: [
          SalesforceInteractions.listener("submit", "<registration form>", () => {
            const $ = SalesforceInteractions.cashDom;
            const profile = { email: $("<email>").val(), firstName: $("<first>").val(), lastName: $("<last>").val() };
            // send only once the platform confirms the registration
            SalesforceInteractions.DisplayUtils.pageElementLoaded("<success screen>")
              .then(() => { sendWebsiteEngagement("Registration Success"); sendIdentity(profile); })
              .catch(() => {});
          }),
        ],
      },
      {
        name: "Category_Page",
        isMatch: () => elementWithin("<listing component selector>"),
        interaction: {
          name: "Category Page Visit",
          eventType: "categoryEngagement",
          pageName: () => clean(getPageData()?.pageName) || pageTitle(),
          pageType: () => clean(getPageData()?.pageType)?.toLowerCase() || "page",
          categoryId: () => window.location.pathname.replace(/\/$/, "").split("/").filter(Boolean).pop() || null,
          categoryName: () => clean(getPageData()?.pageName) || pageTitle(),
          ...taxonomyFields(),
        },
      },
      {
        name: "Content_Page",
        isMatch: () => getPageData()?.pageType === "<content page type>",
        interaction: { name: "Content Page Visit", eventType: "contentEngagement", ...contentFields(), ...taxonomyFields() },
        listeners: [
          // selectors verified on the LOGGED-IN DOM
          SalesforceInteractions.listener("click", "<play button>", () =>
            sendContentAction(clean(getPageData()?.["<type key>"]) === "Podcast" ? "Podcast Played" : "Video Played")),
          SalesforceInteractions.listener("click", "main a[href$='.pdf' i]", () => sendContentAction("Material Downloaded")),
          SalesforceInteractions.listener("click", "<outbound link selector>", () => sendContentAction("External Link Clicked")),
        ],
      },
    ],
  };

  // Wait for the data layer before init so page types and identity can read it.
  const dataLayerReady = () =>
    new Promise((done) => {
      let attempts = 0;
      const check = () => (getPageData() || ++attempts >= 50 ? done() : setTimeout(check, 100));
      check();
    });

  dataLayerReady().then(() => {
    SalesforceInteractions.initSitemap(config);
    sendLoginIdentity();

    /* First visit: the sitemap starts while the cookie banner is open (opt-out), so the landing
       page view and its personalization are dropped. Re-run once on opt-in. The Personalization
       module re-arms only on OnShutDown and processes matches only after OnInitSitemap. */
    const hasTrackingOptIn = () =>
      (SalesforceInteractions.getConsents() || []).some(
        (c) => (c.consent || c).status === SalesforceInteractions.ConsentStatus.OptIn
      );
    if (!hasTrackingOptIn()) {
      const rerunOnOptIn = () =>
        setTimeout(() => {
          if (!hasTrackingOptIn()) return;
          window.removeEventListener("OneTrustGroupsUpdated", rerunOnOptIn);
          const events = SalesforceInteractions.CustomEvents;
          document.dispatchEvent(new CustomEvent(events.OnShutDown, { detail: { message: "consent opt-in rerun" } }));
          document.dispatchEvent(new CustomEvent(events.OnInitSitemap, { detail: { sitemapConfig: config } }));
          SalesforceInteractions.initSitemap(config);
          sendLoginIdentity();
        }, 500);
      window.addEventListener("OneTrustGroupsUpdated", rerunOnOptIn); // <CMP consent-change event>
    }
  });
});
