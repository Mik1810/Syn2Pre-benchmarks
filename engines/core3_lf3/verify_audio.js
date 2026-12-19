/* Run with Node.js. Extract exact filter code used by the dashboard. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('lab.html','utf8').split("'use strict';\n")[1].split('const $=')[0];
const c={};vm.createContext(c);vm.runInContext(code,c);
vm.runInContext(`
const x=Array.from({length:16000},(_,i)=>Math.sin(2*Math.PI*1000*i/16000));
const p=fftPower(x,0,512);if(p.indexOf(Math.max(...p))!==32)throw Error('Incorrect FFT peak');
for(const kind of ['fft','logmel','cochlear']){const f=audioFeatures(x,16000,kind,512,10,40);if(f.count!==97||f.frames[0].length!==(kind==='fft'?256:40)||!f.frames.every(r=>r.every(Number.isFinite)))throw Error(kind);}
const a=audioFeatures(x,16000,'logmel',512,10,40).frames[0], b=audioFeatures(x,16000,'cochlear',512,10,40).frames[0];if(a.every((v,i)=>v===b[i]))throw Error('Filterbanks identical');
const silent=audioFeatures([0],16000,'logmel',512,10,40).frames;if(!silent.every(r=>r.every(Number.isFinite)))throw Error('Nonfinite silence');
`,c);console.log('PASS: 1 kHz FFT bin 32; 97 frames/second clip; 256/40/40 dimensions, silence, distinct filterbanks');
