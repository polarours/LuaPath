/* Language switcher for the LuaPath site.
 *
 * The site ships both language tracks in one build, laid out side by side
 * (`zh/` next to `en/`, `pitfalls/中文版/` next to `pitfalls/en/`). Material's
 * alternate-language dropdown is a static list of two links in the header,
 * which would drop the reader on a language home page and lose the page they
 * were reading. This script rewrites those two links on every page: the link
 * for the language you are already in points at the page you are on (and is
 * marked as current), the other points at the same page in the other track.
 *
 * No build-time data is needed. The two chapter and pitfall tracks are mirror
 * images, and the few trees that are not shaped that way -- `references/`
 * carries a `.zh-CN` suffix, the roadmap uses `README.zh-CN.md`, and the two
 * landing pages have their own names -- are handled by the rules below.
 */
(function () {
  "use strict";

  var ROADMAP = "lua-mastery-roadmap/";
  var PITFALL_EN = "pitfalls/en/";
  var PITFALL_ZH = "pitfalls/中文版/";
  var REFERENCE = "references/";

  // Percent-encoded paths are decoded first: one pitfall directory is
  // literally named 中文版, and matching characters is clearer than matching
  // escape sequences.
  function decodePath(pathname) {
    try {
      return decodeURIComponent(pathname);
    } catch (error) {
      return pathname;
    }
  }

  function swapPrefix(path, from, to) {
    return path.indexOf(from) === 0 ? to + path.slice(from.length) : null;
  }

  function toChinese(path) {
    var swapped = swapPrefix(path, "en/", "zh/") ||
                  swapPrefix(path, PITFALL_EN, PITFALL_ZH);
    if (swapped) return swapped;
    if (path === "" || path === "index/") return "zh-index/";
    if (path.indexOf(REFERENCE) === 0 && path.indexOf(".zh-CN/") < 0) {
      return path.replace(/\/$/, "") + ".zh-CN/";
    }
    if (path === "GLOSSARY/") return "GLOSSARY.zh-CN/";
    if (path.indexOf(ROADMAP) === 0 && path.indexOf("README.zh-CN") < 0) {
      return path + "README.zh-CN/";
    }
    return null;
  }

  function toEnglish(path) {
    var swapped = swapPrefix(path, "zh/", "en/") ||
                  swapPrefix(path, PITFALL_ZH, PITFALL_EN);
    if (swapped) return swapped;
    if (path === "zh-index/") return "";
    if (path.indexOf(REFERENCE) === 0 && path.indexOf(".zh-CN/") >= 0) {
      return path.replace(".zh-CN/", "/");
    }
    if (path === "GLOSSARY.zh-CN/") return "GLOSSARY/";
    if (path.indexOf(ROADMAP) === 0) {
      return path.replace(/README\.zh-CN\/$/, "");
    }
    return null;
  }

  function isChinese(path) {
    return path.indexOf("zh/") === 0 ||
           path.indexOf(PITFALL_ZH) === 0 ||
           path === "zh-index/" ||
           path === "GLOSSARY.zh-CN/" ||
           path.indexOf("zh-CN/") >= 0 ||
           (path.indexOf(ROADMAP) === 0 && path.indexOf("README.zh-CN") >= 0);
  }

  function run() {
    var dropdown = document.querySelector(".md-select");
    if (!dropdown) return;

    var english = dropdown.querySelector(".md-select__link[hreflang='en']");
    var chinese = dropdown.querySelector(".md-select__link[hreflang='zh-Hans']");
    if (!english || !chinese) return;

    // The site may live under a subpath (…/LuaPath/), so the root comes from
    // the link the theme already generated rather than being hard-coded.
    var root = new URL(english.href).pathname;
    var current = decodePath(window.location.pathname);
    var path = current.indexOf(root) === 0 ? current.slice(root.length) : current;

    var inChinese = isChinese(path);
    // Staying in a language means staying on this page; switching to the
    // other language means the same page there, or its home page when the
    // page exists in only one track (the generated examples index, for one).
    var englishTarget = inChinese ? toEnglish(path) : path;
    var chineseTarget = inChinese ? path : toChinese(path);
    if (englishTarget === null) englishTarget = "";
    if (chineseTarget === null) chineseTarget = "zh-index/";

    english.href = root + englishTarget;
    chinese.href = root + chineseTarget;

    english.removeAttribute("aria-current");
    chinese.removeAttribute("aria-current");
    (inChinese ? chinese : english).setAttribute("aria-current", "page");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
