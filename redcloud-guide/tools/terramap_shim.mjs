globalThis.self = globalThis;
globalThis.__msgs = [];
globalThis.postMessage = (msg) => { globalThis.__msgs.push(msg); };
globalThis.addEventListener = () => {};
globalThis.FileReaderSync = class {
  readAsArrayBuffer(buf) { return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength); }
};
export {};