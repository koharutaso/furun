{
const LIVE=!/claude/.test(location.hostname),ROOT=document.body.dataset.root,START=document.body.dataset.place;
const $=i=>document.getElementById(i),INK='#302a5e';
// 地点番号:[表示名,列,行,幅,高さ]（半マス単位、1始まり）。列なしは地図の外
const P={47412:['北海道',22,1,5,4],47575:['青森',23,6,4,2],47582:['秋田',23,8,2,2],47584:['岩手',25,8,2,2],47588:['山形',23,10,2,2],47590:['宮城',25,10,2,2],47605:['石川',15,13,2,2],47607:['富山',17,13,2,2],47604:['新潟',19,12,4,2],47595:['福島',23,12,4,2],47616:['福井',15,15,2,2],47632:['岐阜',17,15,2,4],47610:['長野',19,14,2,5],47624:['群馬',21,14,2,2],47615:['栃木',23,14,2,2],47629:['茨城',25,14,2,2],47741:['島根',7,17,2,2],47746:['鳥取',9,17,2,2],47770:['兵庫',11,17,2,4],47759:['京都',13,17,2,2],47761:['滋賀',15,17,2,2],47636:['愛知',17,19,2,2],47638:['山梨',21,16,2,3],47626:['埼玉',23,16,2,2],47662:['東京',23,18,2,2],47682:['千葉',25,16,2,4],47784:['山口',5,19,2,2],47765:['広島',7,19,2,2],47768:['岡山',9,19,2,2],47772:['大阪',13,19,2,2],47780:['奈良',15,19,2,2],47651:['三重',15,21,2,2],47656:['静岡',19,19,4,2],47670:['神奈川',23,20,2,2],47813:['佐賀',1,22,2,2],47807:['福岡',3,22,2,2],47887:['愛媛',8,22,2,2],47891:['香川',10,22,2,2],47777:['和歌山',13,21,2,2],47817:['長崎',1,24,2,2],47819:['熊本',3,24,2,2],47815:['大分',5,22,2,2],47893:['高知',8,24,2,2],47895:['徳島',10,24,2,2],47827:['鹿児島',3,26,2,2],47830:['宮崎',5,24,2,3],47936:['沖縄',1,29,2,2],
47407:['旭川'],47430:['函館'],47418:['釧路'],47520:['新庄'],47612:['上越高田'],47678:['八丈島'],47663:['尾鷲'],47836:['屋久島'],47909:['奄美名瀬'],47918:['石垣島']};
// プルダウンの並び（北から順、都道府県コード順）
const ORD='47412 47575 47584 47590 47582 47588 47595 47629 47615 47624 47626 47682 47662 47670 47604 47607 47605 47616 47638 47610 47632 47656 47636 47651 47761 47759 47772 47770 47780 47777 47746 47741 47768 47765 47784 47895 47891 47887 47893 47807 47813 47817 47819 47815 47830 47827 47936'.split(' ');
const ORDX='47407 47418 47430 47520 47612 47663 47678 47836 47909 47918'.split(' ');
const L=n=>n<1?0:n<3?1:n<7?2:n<14?3:4;
const eye=(x,y,s,c)=>`<circle cx="${x}" cy="${y}" r="${s}" fill="${c}"/>`;
// 気分の顔：0にっこり 1ふつう 2うーん 3ひえー 4ぐるぐる
function face(l,c,cheek='#ff8fb1'){const st=`fill="none" stroke="${c}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"`;
 const e=[`<path d="M8 13q5-8 10 0M42 13q5-8 10 0" ${st}/>`,eye(14,11,4,c)+eye(46,11,4,c),eye(14,12,4,c)+eye(46,12,4,c),`<path d="M9 6l9 5-9 5M51 6l-9 5 9 5" ${st}/>`,`<path d="M9 6l9 10M18 6l-9 10M42 6l9 10M51 6l-9 10" ${st}/>`][l];
 const m=[`<path d="M23 16q7 11 14 0" ${st}/>`,`<path d="M24 18q6 6 12 0" ${st}/>`,`<path d="M25 21h10" ${st}/>`,`<path d="M21 22q4.5-6 9 0t9 0" ${st}/>`,`<ellipse cx="30" cy="21" rx="6" ry="6" fill="${c}"/>`][l];
 return `<ellipse cx="5" cy="20" rx="5" ry="3.4" fill="${cheek}"/><ellipse cx="55" cy="20" rx="5" ry="3.4" fill="${cheek}"/>`+e+m}
const fsvg=(l)=>`<svg viewBox="-1 0 62 30" aria-hidden="true">${face(l,l>2?'#fff':INK)}</svg>`;
const md=s=>{const a=s.split('-');return +a[1]+'/'+ +a[2]},ymd=s=>{const a=s.split('-');return +a[0]+'/'+ +a[1]+'/'+ +a[2]};
const gap=(a,b)=>Math.round((Date.parse(b)-Date.parse(a))/864e5);
let D,cur;

function prep(s){ // 今日の分を重ねて、連続日数と順位を出す
 const r=s.run;s.label=P[s.id][0];s.rain=!s.pend&&s.now!==null&&s.now>0;
 s.n=(r?r[0]:0)+(s.rain?1:0);s.start=r?r[1]:D.today;s.mm=(r?r[2]:0)+(s.rain?s.now:0);
 s.wait=s.n>0&&!s.rain;s.dry=s.n?0:s.wet?gap(s.wet,D.today):0;
 let up=0;for(const k in s.h)if(+k>s.n)up+=s.h[k];s.rank=up+1;s.tie=!!s.h[s.n];s.max=s.top[0]}
function tile(s){const p=P[s.id],w=s.label.length>2&&!(p[3]>2)?' class="w"':'';
 return `<button class="t l${L(s.n)}${p[3]>4?' hk':''}" data-id="${s.id}" ${p[1]?`style="grid-area:${p[2]}/${p[1]}/span ${p[4]}/span ${p[3]}"`:''} aria-label="${s.label} ${s.n}日連続"><i${w}>${s.label}</i>${fsvg(L(s.n))}<b>${s.n}</b></button>`}
const row=(k,w,t,c='')=>`<li class="${c}"><span class="pop">${k}</span><div class="b" style="--w:${Math.max(3,w)}%"><span>${t}</span></div></li>`;

function tank(s){
 const B=478,T=112,H=B-T,rec=Math.max(s.max[0],s.n),f=s.n?Math.max(.1,s.n/rec):0,y=B-H*f,l=L(s.n),X=60,W=300;
 const drops=s.rain?Array.from({length:13},(_,i)=>`<path class="drop" style="animation-delay:-${(i*.37)%1.1}s" d="M${78+i*22} ${10+i*37%60}q-7 12 0 16q7-4 0-16z" fill="#fff"/>`).join(''):'';
 const sun=s.n?'':`<g transform="translate(300 74)"><circle r="42" fill="#ffd23c"/>${Array.from({length:10},(_,i)=>`<rect x="-5" y="-66" width="10" height="16" rx="5" fill="#ffd23c" transform="rotate(${i*36})"/>`).join('')}<g transform="translate(-24 -13) scale(.8)">${face(0,INK)}</g></g>`;
 const cloud=s.n?`<g transform="translate(96 4)"><path d="M40 92a34 34 0 0 1 2-68a50 50 0 0 1 92-6a42 42 0 0 1 58 34a24 24 0 0 1-6 40z" fill="#fff"/><g transform="translate(82 38) scale(1.05)">${face(Math.min(l,3),INK)}</g></g>`:'';
 const ty=s.n?Math.min(y-112,B-176):B-176;
 const ring=s.n?`<ellipse cx="0" cy="118" rx="84" ry="25" fill="#ff5c93"/><path d="M-58 101l18-6 6 42-20-4zM58 101l-18-6-6 42 20-4zM-10 94h20v49h-20z" fill="#fff"/>`:'';
 const teru=`<g transform="translate(${X+W/2} ${ty})"><g class="bob"><path d="M-26 62Q-62 118-72 160q12 14 24 0q12 14 24 0q12 14 24 0q12 14 24 0q12 14 24 0q12 14 24 0Q62 118 26 62z" fill="#fff" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>${ring}<circle cy="26" r="50" fill="#fff" stroke="${INK}" stroke-width="6"/><g transform="translate(-34 10) scale(1.13)">${face(l,INK)}</g><path d="M-30 68q30 14 60 0" stroke="#ff5c93" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M0 76l-17-8v17zM0 76l17-8v17z" fill="#ffdb45" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/></g></g>`;
 let wv=`M${X-20} ${y}`;for(let i=0;i<6;i++)wv+='q20-14 40 0t40 0';
 const water=f?`<path class="wave" d="${wv}V${B+20}H${X-20}z" fill="#4b9bff" opacity=".82"/>`:'';
 const mark=(d,t,b)=>{const yy=B-H*d/rec;return `<path d="M${X+W-4} ${yy}h22" stroke="${INK}" stroke-width="6" stroke-linecap="round"/><text x="${X+W+28}" y="${yy-1}" font-size="17" font-weight="700">${t}</text><text x="${X+W+28}" y="${yy+22}" font-size="22" font-family="var(--pop)">${b}</text>`};
 const m10=s.top[9],mk=mark(s.max[0],'歴代1位',s.max[0]+'日')+(m10&&(rec-m10[0])/rec>.16&&m10[0]/rec>.14?mark(m10[0],'10位',m10[0]+'日'):'');
 $('tank').innerHTML=`<defs><clipPath id="cp"><rect x="${X}" y="${T-30}" width="${W}" height="${B-T+30}" rx="46"/></clipPath></defs><g fill="${INK}">
 <rect x="${X}" y="${T-30}" width="${W}" height="${B-T+30}" rx="46" fill="#fff" opacity=".45"/>${sun}
 <g clip-path="url(#cp)">${f<.8?drops:''}</g>${f>.72?cloud+teru:cloud+teru}<g clip-path="url(#cp)">${water}</g>
 <path d="M${X} ${T-22}V${B-46}a46 46 0 0 0 46 46h${W-92}a46 46 0 0 0 46-46V${T-22}" fill="none" stroke="${INK}" stroke-width="8" stroke-linecap="round"/>
 <path d="M${X+24} ${T+40}v90" stroke="#fff" stroke-width="10" stroke-linecap="round"/>${mk}
 <g transform="translate(66 484)"><path d="M-52 34q-6-44 36-46q42-2 44 46z" fill="#5fca6b" stroke="${INK}" stroke-width="6"/><circle cx="-34" cy="-10" r="14" fill="#5fca6b" stroke="${INK}" stroke-width="6"/><circle cx="8" cy="-10" r="14" fill="#5fca6b" stroke="${INK}" stroke-width="6"/>${eye(-34,-10,5,INK)+eye(8,-10,5,INK)}<path d="M-28 12q15 12 30 0" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round"/></g></g>`}

function show(id,save){
 const s=D.st.find(x=>x.id===id);if(!s)return;cur=id;$('place').value=id;
 for(const b of document.querySelectorAll('.t'))b.setAttribute('aria-pressed',b.dataset.id===id);
 const rk=`${s.rank.toLocaleString()}位${s.tie?'タイ':''}`,left=s.max[0]-s.n,y0=ymd(s.first).split('/')[0];
 $('num').textContent=s.n;$('num').style.color=s.n?'#fff':'#ffdb45';$('unit').textContent=s.n?'日':'日。';$('say').textContent=s.n?'連続で降ってる！':'雨はおやすみ中';
 $('sub').textContent=s.n?(s.pend?`きのうの分は集計待ち。${md(s.run[1])}から続いてる`:s.wait?`今日はまだ記録なし。降れば${s.n+1}日連続！`:`${md(s.start)}から、あわせて${s.mm.toFixed(1)}mm`):`雨なし${s.dry}日目。最後に降ったのは${md(s.wet)}`;
 $('rk').textContent=s.n?(left<0?'歴代1位、更新中！！':left===0?'歴代1位に並んだ！！':`歴代 ${rk}`):`歴代1位は ${s.max[0]}日連続`;
 $('rk2').textContent=s.n?(left>0?`1位は${s.max[0]}日連続（${ymd(s.max[1])}から）。あと${left}日で並ぶ`:`これまでの1位は${s.max[0]}日連続（${ymd(s.max[1])}から）`):`${ymd(s.max[1])}〜${ymd(s.max[2])}（${y0}年からの記録）`;
 $('share').href='https://twitter.com/intent/tweet?text='+encodeURIComponent((s.n?`${s.label}、${s.n}日連続で降ってる！${left<=0?'歴代1位！！':`歴代${rk}（1位は${s.max[0]}日）`}`:`${s.label}は雨なし${s.dry}日目。連続雨の歴代1位は${s.max[0]}日！`)+'\n#いつまで降るん'+(/claude/.test(location.hostname)?'':`\n${location.origin}/${s.slug}/?${D.today.replace(/-/g,'')}-${s.n}`));
 tank(s);
 // 歴代トップ10に、いまの連続を差し込む
 const M=Math.max(s.max[0],s.n),list=s.top.map(t=>({n:t[0],k:1+s.top.filter(u=>u[0]>t[0]).length+(s.n>t[0]?1:0),t:`${ymd(t[1])}〜${t[1].slice(0,4)===t[2].slice(0,4)?md(t[2]):ymd(t[2])}`}));
 if(s.n)list.push({n:s.n,k:s.rank,t:'いま継続中！',me:1});list.sort((a,b)=>b.n-a.n||(a.me?1:0)-(b.me?1:0));
 $('th').textContent=`${s.label}の歴代トップ10`;$('about').textContent=s.about;
 $('top').innerHTML=list.map(o=>row(o.k>999?'':o.k,o.n/M*100,`<b>${o.n}日</b>${o.t}${o.me&&o.k>999?`（${o.k.toLocaleString()}位）`:''}`,o.me?'me':'')).join('');
 const days=[...s.days,...(s.pend?[[new Date(Date.parse(D.today)-864e5).toISOString().slice(0,10),null,0]]:[]),[D.today,s.now,s.now>0?1:0]].slice(-30);
 $('cal').innerHTML=days.map(([d,mm,w],i)=>{const z=w?mm<.5?.3:Math.min(1,.45+Math.sqrt(mm)/14):0;
  const pic=mm===null?`<text x="22" y="30" text-anchor="middle" font-size="20" fill="${INK}">?</text>`:w?`<g transform="translate(22 24) scale(${z})"><path d="M0-22Q-17 0-17 7a17 14 0 0 0 34 0Q17 0 0-22z" fill="#4b9bff"/><g transform="translate(-12 0) scale(.4)">${face(1,'#fff')}</g></g>`:`<circle cx="22" cy="24" r="6" fill="#ffdb45"/>`;
  return `<div title="${d} ${mm===null?'観測なし':w&&mm<.5?'ぱらっと（0.5mm未満）':mm+'mm'}"><svg viewBox="0 0 44 44" aria-hidden="true">${pic}</svg>${i===days.length-1?'今日':i===0||d.endsWith('-01')?md(d):+d.slice(8)}</div>`}).join('');
 if(save){try{localStorage.setItem('furun-place',id)}catch(e){}
  if(LIVE){history.replaceState(null,'',`/${s.slug}/`);document.title=`${s.full}の連続雨は今日で何日？歴代何位？｜いつまで降るん`;document.querySelector('h1').textContent=`${s.full}の連続雨は今日で何日？`}else history.replaceState(null,'','#s'+id)}}

const fromHash=()=>{const m=location.hash.match(/^#s(\d{5})$/);return m&&P[m[1]]?m[1]:null};
async function boot(){
 D=await(await fetch(ROOT+'data.json',{cache:'no-cache'})).json();D.st=D.st.filter(s=>P[s.id]);D.st.forEach(prep);
 const by=id=>D.st.find(s=>s.id===id),mp=D.st.filter(s=>P[s.id][1]),ex=ORDX.map(by).filter(Boolean);
 mp.sort((a,b)=>P[a.id][2]-P[b.id][2]||P[a.id][1]-P[b.id][1]);
 $('map').innerHTML=mp.map(tile).join('');$('ex').innerHTML=ex.map(tile).join('');
 const op=s=>`<option value="${s.id}">${s.label}</option>`;$('place').innerHTML=ORD.map(by).filter(Boolean).map(op).join('')+`<optgroup label="ほかの街">${ORDX.map(by).filter(Boolean).map(op).join('')}</optgroup>`;
 $('key').innerHTML=['おやすみ中','1〜2日','3〜6日','7〜13日','14日以上'].map((t,i)=>`<li><span class="l${i}">${fsvg(i)}</span>${t}</li>`).join('');
 $('cnt').innerHTML=(c=>c?`${D.st.length}の街のうち<b>${c}</b>で2日以上連続中`:'いまは全国で雨おやすみ')(D.st.filter(s=>s.n>1).length);
 const now=D.st.filter(s=>s.n).sort((a,b)=>b.n-a.n||b.mm-a.mm),top=now.slice(0,10);
 $('now').innerHTML=top.length?top.map(s=>row(1+now.filter(u=>u.n>s.n).length,s.n/top[0].n*100,`<b>${s.n}日</b>${s.label}（この街で歴代${s.rank.toLocaleString()}位${s.tie?'タイ':''}）`)).join(''):'<li>いまは全国どこも降り続いてないよ</li>';
 const all=D.st.flatMap(s=>[...s.top.map(t=>[...t,s.label]),...(s.n?[[s.n,s.start,null,s.label]]:[])]).sort((a,b)=>b[0]-a[0]||(a[1]<b[1]?-1:1)),a10=all.slice(0,10);
 $('all').innerHTML=a10.map(t=>row(1+all.filter(u=>u[0]>t[0]).length,t[0]/a10[0][0]*100,`<b>${t[0]}日</b>${t[3]}　${ymd(t[1])}から${t[2]?'':'（継続中！）'}`)).join('');
 $('clock').textContent=`${md(D.today)} ${D.clock}までの観測`;
 const old=Date.now()-Date.parse(`${D.today}T${D.clock==='24:00'?'23:59':D.clock}:00+09:00`);
 if(old>26*36e5){$('late').hidden=false;$('late').textContent=`データの更新が止まってるみたい。いま見えてるのは${md(D.today)}時点の数字だよ。`}
 let saved=null;try{saved=localStorage.getItem('furun-place')}catch(e){}
 show(fromHash()||START||(by(saved)?saved:null)||'47662'); // 初期表示は東京
 document.addEventListener('click',e=>{const a=e.target.closest('#towns a,.logo');if(a&&!LIVE)e.preventDefault();const b=e.target.closest('.t')||(LIVE?null:e.target.closest('#towns a'));if(b){show(b.dataset.id,1);scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}});
 $('place').addEventListener('change',e=>show(e.target.value,1));
 addEventListener('hashchange',()=>{const h=fromHash();if(h)show(h)})}
boot().catch(e=>{$('say').textContent='データを読めなかった…';$('sub').textContent='少し待ってから、もう一度開いてみてね。';console.error(e)});
}
