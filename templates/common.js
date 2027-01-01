const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
// {漢字|かな} → ruby，[[詞]] → 底線
const rb=s=>esc(s).replace(/\{([^{}|]+)\|([^{}|]+)\}/g,'<ruby>$1<rt>$2</rt></ruby>').replace(/\[\[(.+?)\]\]/g,'<u>$1</u>');
const plain=s=>s.replace(/\{([^{}|]+)\|[^{}|]+\}/g,'$1').replace(/\[\[|\]\]/g,'');
const KEY='jlpt-state',store={get(k,d){try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
// 狀態：每筆最後一格是時間戳，合併時取較新的
let S=Object.assign({done:{},srs:{},wrong:{}},store.get(KEY,{}));
const merge=(a,b)=>{const o={};for(const k of['done','srs','wrong']){o[k]={...a[k]};for(const[i,v]of Object.entries(b[k]||{}))if(!o[k][i]||v.at(-1)>o[k][i].at(-1))o[k][i]=v}return o};
const today=()=>Math.floor((Date.now()-new Date().getTimezoneOffset()*6e4)/864e5);
const GAP=[1,3,7,14,30,60,120];
let timer;const save=()=>{store.set(KEY,S);clearTimeout(timer);timer=setTimeout(()=>sync().catch(()=>{}),1500)};
// 選用：用私人 Gist 在手機與電腦間同步
const FILE='jlpt-progress.json';
async function gh(path,opt={}){const t=store.get('jlpt-token','');const r=await fetch('https://api.github.com'+path,{...opt,cache:'no-store',headers:{Authorization:'Bearer '+t,Accept:'application/vnd.github+json'}});if(!r.ok)throw Error(r.status);return r.json()}
async function sync(){if(!store.get('jlpt-token',''))return false;
 let id=store.get('jlpt-gist','');
 if(!id){for(let p=1;p<11&&!id;p++){const l=await gh('/gists?per_page=100&page='+p);id=(l.find(g=>g.files[FILE])||{}).id||'';if(l.length<100)break}}
 if(id){const f=(await gh('/gists/'+id)).files[FILE];let t=f.content;if(f.truncated)t=await(await fetch(f.raw_url)).text();
  const remote=JSON.parse(t);S=merge(S,remote);store.set(KEY,S);
  const str=JSON.stringify(S);if(str!==JSON.stringify(merge(remote,{})))await gh('/gists/'+id,{method:'PATCH',body:JSON.stringify({files:{[FILE]:{content:str}}})})}
 else id=(await gh('/gists',{method:'POST',body:JSON.stringify({public:false,description:'JLPT progress',files:{[FILE]:{content:JSON.stringify(S)}}})})).id;
 store.set('jlpt-gist',id);return true}
addEventListener('pagehide',()=>{if(timer)store.set(KEY,S)});
// 發音：只播放事先做好的日文音檔。沒有音檔時才用裝置語音，而且必須是日文語音，絕不用中文語音代唸
let rate=store.get('jlpt-rate',1);const AUD=window.AUD||{},player=new Audio();let queue=[],btn=null;
const setBtn=b=>{if(btn)btn.classList.remove('on');btn=b;if(b)b.classList.add('on')};
function stop(){queue=[];player.pause();if('speechSynthesis'in window)speechSynthesis.cancel();setBtn(null)}
function toast(m){let t=$('#toast');if(!t){t=document.createElement('div');t.id='toast';t.setAttribute('role','status');document.body.append(t)}t.textContent=m;t.hidden=false;clearTimeout(toast.t);toast.t=setTimeout(()=>t.hidden=true,3500)}
function next(){const l=queue.shift();if(!l){setBtn(null);return}const t=plain(l.t),h=l.h||AUD[(l.s==='男'?'m':'f')+t];
 if(h){player.src=(window.AUDSRC&&AUDSRC[h])||`audio/${h}.mp3`;player.defaultPlaybackRate=rate;player.playbackRate=rate;applyVol();player.onended=next;player.onerror=()=>device(t);player.play().catch(()=>{});}else device(t)}
function device(t){const v='speechSynthesis'in window&&speechSynthesis.getVoices().find(v=>/^ja/i.test(v.lang));
 if(!v){stop();toast('這一句的日文音檔還沒做好，重新執行 publish.py 就會補上');return}
 const u=new SpeechSynthesisUtterance(t);u.lang='ja-JP';u.voice=v;u.rate=rate;u.volume=vol;u.onend=next;speechSynthesis.speak(u)}
function say(lines,b){const same=b&&b===btn;stop();if(same)return;queue=[...lines];setBtn(b);next()}
if('speechSynthesis'in window)speechSynthesis.getVoices();
document.addEventListener('click',e=>{const b=e.target.closest('[data-say]');if(b)say(JSON.parse(b.dataset.say),b)});
// 音量。iPhone／iPad 不讓網頁改 player.volume，改用 Web Audio 的增益節點
let vol=store.get('jlpt-vol',1),gain=null,ctx=null;
const fixedVol=(()=>{const a=new Audio();a.volume=.5;return a.volume!==.5})();
function applyVol(){if(!fixedVol){player.volume=vol;return}
 const C=window.AudioContext||window.webkitAudioContext;if(!C||!gain&&vol===1)return;
 if(!gain){ctx=new C();gain=ctx.createGain();ctx.createMediaElementSource(player).connect(gain).connect(ctx.destination)}
 gain.gain.value=vol;if(ctx.state!=='running')ctx.resume()}
function volume(b){const bar=document.createElement('div');bar.id='volbar';bar.hidden=true;
 bar.innerHTML='<input type="range" min="0" max="100" step="5" aria-label="語音音量"><output></output>';$('header').append(bar);
 const r=$('input',bar),o=$('output',bar),show=()=>o.textContent=Math.round(vol*100)+'%';r.value=vol*100;show();
 b.onclick=()=>{bar.hidden=!bar.hidden;b.setAttribute('aria-expanded',!bar.hidden)};
 r.oninput=()=>{vol=r.value/100;store.set('jlpt-vol',vol);applyVol();show()}}
// 日間／夜間：按過之後記住選擇，沒按過就跟著系統
const sysDark=matchMedia('(prefers-color-scheme:dark)'),isDark=()=>(store.get('jlpt-theme','')||(sysDark.matches?'dark':'light'))==='dark';
function theme(){const t=store.get('jlpt-theme',''),b=$('#theme');if(t)document.documentElement.dataset.theme=t;
 if(b){b.textContent=isDark()?'☀️':'🌙';b.setAttribute('aria-label',isDark()?'切換成日間模式':'切換成夜間模式')}}
theme();sysDark.addEventListener?.('change',theme);
const furi=()=>document.body.classList.toggle('nofuri',!store.get('jlpt-furi',true));
document.addEventListener('DOMContentLoaded',()=>{furi();const b=$('#furi');if(b)b.onclick=()=>{store.set('jlpt-furi',!store.get('jlpt-furi',true));furi()};
 const v=$('#vol');if(v)volume(v);const t=$('#theme');if(t){theme();t.onclick=()=>{store.set('jlpt-theme',isDark()?'light':'dark');theme()}}});
const ICON='<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9z" fill="currentColor"/><path d="M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
const sayBtn=(t,h,label='')=>`<button class="spk" data-say="${esc(JSON.stringify((Array.isArray(t)?t:[t]).map(x=>({t:plain(x),h}))))}" aria-label="播放日文發音">${ICON}${label}</button>`;
