const decode = (s) => {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s);
  let a = atob(s),
    b = new Uint8Array(a.length);
  for (let i = 0; i < a.length; i++) b[i] = a.charCodeAt(i);
  return b;
};
self.fetch = async (path) => {
  const k = String(path).split("/").pop();
  if (!files[k]) throw Error("Offline runtime lacks " + k);
  return new Response(decode(files[k]), {
    headers: {
      "Content-Type": k.endsWith("wasm")
        ? "application/wasm"
        : "application/octet-stream",
    },
  });
};
async function init() {
  const py = await loadPyodide({ indexURL: "https://offline.invalid/" });
  py.unpackArchive(decode("ARCHIVE"), "zip");
  py.runPython("from bridge import dispatch");
  return py;
}
const ready = init();
onmessage = async ({ data: { id, args } }) => {
  try {
    const py = await ready;
    py.globals.set("request_json", JSON.stringify(args));
    postMessage({
      id,
      result: JSON.parse(py.runPython("dispatch(request_json)")),
    });
  } catch (e) {
    postMessage({
      id,
      error: String(e).trim().split("\n").slice(-2).join(" "),
    });
  }
};
