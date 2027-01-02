/*
 * Page "MFA": menus that select one diagram.
 *   <div class="mfa" data-kind="mechanisms">  one menu: the mechanism
 *   <div class="mfa" data-kind="attacks">     two menus: threat model, then mechanism
 *
 * The text inside each <div> is only for whoever edits the page in Obsidian, which does
 * not show an empty <div>. On the website, this script replaces it with the menus.
 *
 * To add a diagram: put it in figures-MFA/<folder>/<mechanism>.svg, next to the page,
 * then add the mechanism to the list of its threat model in THREATS.
 * The summary table is in the page itself (MFA.md).
 */
(() => {
  const MECHANISMS = {
    "sms": "SMS",
    "authenticator-app": "Authenticator app",
    "security-key": "Security key",
    "smartphone-app": "Smartphone app",
    "trusted-device": "Trusted device",
    "all-mechanisms": "Any mechanism"
  };
  const NORMAL = {
    "1-normal": ["Normal login", ["sms", "authenticator-app", "security-key", "smartphone-app", "trusted-device"]]
  };
  const THREATS = {
    "2-password-only": ["Password only", ["all-mechanisms"]],
    "3-evil-proxy": ["Evil proxy", ["sms", "authenticator-app", "security-key", "smartphone-app", "trusted-device"]],
    "4-voice-phishing": ["Voice phishing", ["sms", "authenticator-app", "smartphone-app"]],
    "5-mfa-bombing": ["MFA bombing", ["smartphone-app"]],
    "6-sim-swap": ["SIM swap", ["sms"]],
    "7-screen-grabbing": ["Screen grabbing", ["sms", "authenticator-app"]],
    "8-ss7-routing": ["SS7 routing", ["sms"]]
  };
  // Relative to the page, so the folder that contains both can be moved.
  // The page is served as "MFA/", hence the "../".
  const FIGURES = "../figures-MFA/";

  const addMenu = (row, label) => {
    const box = document.createElement("label");
    const menu = document.createElement("select");
    box.append(label, menu);
    row.append(box);
    return menu;
  };

  document$.subscribe(() => {
    document.querySelectorAll(".mfa[data-kind]:not(.ready)").forEach(box => {
      box.replaceChildren();
      box.classList.add("ready");
      const attacks = box.dataset.kind === "attacks";
      const sets = attacks ? THREATS : NORMAL;
      const row = document.createElement("div");
      row.className = "compare";   // same look as the menus of "Compare the systems"
      const threat = attacks ? addMenu(row, "Threat model") : null;
      const mechanism = addMenu(row, "Mechanism");
      const link = document.createElement("a");
      const img = document.createElement("img");
      const folder = () => threat ? threat.value : Object.keys(sets)[0];

      const show = () => {
        img.src = link.href = new URL(`${FIGURES}${folder()}/${mechanism.value}.svg`, location.href).href;
        img.alt = `${sets[folder()][0]}: ${MECHANISMS[mechanism.value]}`;
      };
      let wanted = "sms";   // last mechanism chosen by the user: kept whenever it is available
      const fill = () => {
        const available = sets[folder()][1];
        mechanism.replaceChildren(...available.map(id => new Option(MECHANISMS[id], id)));
        mechanism.value = available.includes(wanted) ? wanted : available[0];
        show();
      };

      if (threat) {
        for (const [id, [name]] of Object.entries(sets)) threat.add(new Option(name, id));
        threat.addEventListener("change", fill);
      }
      mechanism.addEventListener("change", () => { wanted = mechanism.value; show(); });
      fill();
      link.target = "_blank";
      link.append(img);
      box.append(row, link);
    });
  });
})();
