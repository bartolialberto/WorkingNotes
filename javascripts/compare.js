/*
 * Page "Compare the systems": two menus and two
 * diagrams side by side in each <div class="compare" data-kind="who|what">.
 *
 * The text inside each <div> is only for whoever edits the page in Obsidian, which does
 * not show an empty <div>. On the website, this script replaces it with the menus.
 *
 * To add a system: put name-who.svg and name-what.svg in the folder "figures" next to the page,
 * then add one line to SYSTEMS. ONLY_WHO lists the diagrams without a "what".
 */
(() => {
  const SYSTEMS = {
    "linux": "Linux",
    "windows": "Windows",
    "active-directory": "Windows Active Directory",
    "android": "Android",
    "postgresql": "PostgreSQL",
    "tomcat": "Tomcat",
    "exchange": "Exchange",
    "dovecot": "Dovecot",
    "postfix": "Postfix",
    "github": "GitHub",
    "aws": "Amazon AWS",
    "google-cloud": "Google Cloud"
  };
  const ONLY_WHO = {
    "linux-simple": "Linux, only the basic entries",
    "windows-simple": "Windows, a simple ACL"
  };
  const INITIAL = ["linux", "windows"];
  // Relative to the page, so the folder that contains both can be moved.
  // The page is served as "Compare the systems/", hence the "../".
  const FIGURES = "../figures/";

  document$.subscribe(() => {
    document.querySelectorAll(".compare[data-kind]:not(.ready)").forEach(box => {
      box.replaceChildren();
      box.classList.add("ready");
      const kind = box.dataset.kind;
      const names = kind === "who" ? { ...SYSTEMS, ...ONLY_WHO } : SYSTEMS;
      INITIAL.forEach((initial, i) => {
        const side = document.createElement("div");
        const menu = document.createElement("select");
        const link = document.createElement("a");
        const img = document.createElement("img");
        menu.setAttribute("aria-label", `${i ? "Second" : "First"} system, ${kind}`);
        for (const [id, name] of Object.entries(names))
          menu.add(new Option(name, id, id === initial, id === initial));
        const show = () => {
          img.src = link.href = new URL(`${FIGURES}${menu.value}-${kind}.svg`, location.href).href;
          img.alt = `${names[menu.value]}: ${kind}`;
        };
        menu.addEventListener("change", show);
        show();
        link.target = "_blank";
        link.append(img);
        side.append(menu, link);
        box.append(side);
      });
    });
  });
})();
