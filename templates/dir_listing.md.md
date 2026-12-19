<%*
const folder = tp.file.folder(true);
const title = folder.split("/").pop();

const files = app.vault.getFiles()
    .filter(f =>
        f.parent.path === folder &&
        f.name !== "index.md" &&
        !f.name.startsWith("Untitled")
    )
    .sort((a, b) => a.name.localeCompare(b.name));

const folders = app.vault.getAllFolders()
    .filter(f => f.parent && f.parent.path === folder)
    .sort((a, b) => a.name.localeCompare(b.name));

let content = `# ${title}\n\n`;

for (const f of folders) {
    content += `- [${f.name}/](${f.name}/)\n`;
}
for (const f of files) {
    content += `- [${f.name}](${f.name})\n`;
}

await tp.file.create_new(
    content,
    "index",
    false,
    app.vault.getAbstractFileByPath(folder)
);

await tp.file.move(`${folder}/index`, app.vault.getAbstractFileByPath(folder));
_%>