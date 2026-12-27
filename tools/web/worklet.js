// The sound card of page.js: sound.c, on the browser's audio thread.
class Card extends AudioWorkletProcessor {
  constructor({ processorOptions: { code, wad } }) {
    super();
    this.c = new WebAssembly.Instance(new WebAssembly.Module(code)).exports;
    const at = this.c.start(wad.length);
    new Uint8Array(this.c.memory.buffer).set(wad, at);
    this.port.onmessage = ({ data }) => {
      for (let i = 0; i + 6 <= data.length; i += 6) { new Uint8Array(this.c.memory.buffer).set(data.subarray(i, i + 6), this.c.record()); this.c.play(); }
    };
  }
  process(inputs, [out]) {
    const n = out[0].length, both = new Float32Array(this.c.memory.buffer, this.c.render(n), 2 * n);
    for (let i = 0; i < n; i++) { out[0][i] = both[2 * i]; if (out[1]) out[1][i] = both[2 * i + 1]; }
    return true;
  }
}
registerProcessor('card', Card);
