// Champs qui ne s'affichent que pour certains choix.
function majChamps() {
  document.querySelectorAll("form").forEach(f => {
    const pilote = f.querySelector('select[name="action"], select[name="analyse"], select[name="graphique"]');
    if (!pilote) return;
    f.querySelectorAll(".si").forEach(c => c.hidden = !c.dataset.si.split(" ").includes(pilote.value));
  });
}
document.addEventListener("change", async e => {
  majChamps();
  const s = e.target.closest("select.depuis");
  if (s && s.value) {
    const rep = await fetch(s.dataset.url + "?source=" + encodeURIComponent(s.value));
    if (rep.ok) document.getElementById(s.dataset.cible).value = (await rep.json()).valeurs;
  }
});
// Coller une colonne Excel dans la grille de saisie.
document.addEventListener("paste", e => {
  const champ = e.target.closest(".grille-saisie input");
  if (!champ) return;
  const lignes = e.clipboardData.getData("text").trim().split(/\r?\n/);
  if (lignes.length === 1 && !lignes[0].includes("\t")) return;
  e.preventDefault();
  const rangs = [...champ.closest("tbody").rows];
  const debut = rangs.indexOf(champ.closest("tr"));
  const col = champ.closest("td").cellIndex;
  lignes.forEach((l, i) => l.split("\t").forEach((v, j) => {
    const cible = rangs[debut + i]?.cells[col + j]?.querySelector("input");
    if (cible) cible.value = v;
  }));
});
document.addEventListener("submit", e => {
  const msg = e.target.dataset.confirmer;
  if (msg && !confirm(msg)) e.preventDefault();
});
document.querySelectorAll(".porte input").forEach(i => i.classList.add("form-control"));
majChamps();
