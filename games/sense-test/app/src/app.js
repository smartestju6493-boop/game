import '@fontsource/black-han-sans/index.css';
import { Capacitor, registerPlugin } from '@capacitor/core';
import { Share } from '@capacitor/share';
import { Clipboard } from '@capacitor/clipboard';
import { App } from '@capacitor/app';
import { StatusBar, Style } from '@capacitor/status-bar';
import { createRank } from './rank.js';
import { SHARE_URL } from './config.js';

const DirectShare = registerPlugin('DirectShare');
const native = Capacitor.isNativePlatform();
const $=s=>document.querySelector(s);
const R=(a,b)=>a+Math.random()*(b-a),RI=(a,b)=>Math.floor(R(a,b+1));
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;

/* ---------- 채점: 절대색감과 같은 곡선. 오차가 K와 같으면 50점 ---------- */
const POW=1.6;
const raw=(e,k)=>100/(1+(Math.abs(e)/k)**POW);
const errAt=(s,k)=>k*(100/s-1)**(1/POW);

/* ---------- 진행 상태 ---------- */
let run=null,tok=0,phase='',H={},autoT=0,revealAt=0,submit=null;
const stage=$('#stage'),area=$('#area');
const later=(fn,ms)=>{const my=tok;setTimeout(()=>{if(my===tok)fn()},ms)};
const frames=fn=>{const my=tok;requestAnimationFrame(function f(now){if(my!==tok)return;if(fn(now)!==false)requestAnimationFrame(f)})};
const stamp=e=>{const n=performance.now();return e&&e.timeStamp&&Math.abs(n-e.timeStamp)<1000?e.timeStamp:n};
const ask=(big,txt)=>{$('#askBig').textContent=big;$('#askTxt').textContent=txt};
const hint=t=>$('#hint').textContent=t;
const confirmWith=fn=>{submit=fn;$('#ok').hidden=false;$('#ok').disabled=true};
const armed=()=>{$('#ok').disabled=false;hint('끌어서 다듬은 뒤 결정하세요')};
/* 라벨이 양 끝에서 잘리지 않도록 위치 비율만큼 당긴다 */
const tag=(f,cls,txt,css)=>`<span class="tag ${cls}" style="left:${f*100}%;transform:translateX(${-f*100}%);${css}">${txt}</span>`;

/* ---------- 종목 1. 비율 ---------- */
const ratio={
  id:'ratio',name:'비율',K:5,fmt:v=>v.toFixed(1)+'%p',mark:'📏',
  bias:m=>Math.abs(m)<1?'좌우로 치우치지 않고 고르게 찍어요':m>0?'정답보다 오른쪽을 누르는 편이에요':'정답보다 왼쪽을 누르는 편이에요',
  play(){
    let q;do q=RI(4,96);while(q===50);
    let f=null;
    ask(q+'%','막대 왼쪽 끝에서 '+q+'% 되는 지점은?');
    hint('막대를 누르고 끌어서 맞추세요');
    area.innerHTML='<div class="rb" id="rb" tabindex="0" role="slider" aria-label="막대 위의 지점" aria-valuetext="직접 보고 맞추세요"></div>';
    const rb=$('#rb');
    const put=v=>{f=clamp(v);rb.innerHTML=`<i class="pin" style="left:${f*100}%"></i>`;armed()};
    H.drag=e=>{const r=rb.getBoundingClientRect();put((e.clientX-r.left)/r.width)};
    H.nudge=d=>put((f??.5)+d*.005);
    confirmWith(()=>{
      const me=f*100,e=me-q;
      rb.innerHTML=`<i class="fill" style="width:${q}%"></i><i class="pin" style="left:${me}%"></i><i class="pin ans" style="left:${q}%"></i>`+tag(q/100,'ans pop','정답 '+q+'%','bottom:66px')+tag(f,'','나 '+me.toFixed(1)+'%','top:90px');
      done({sc:raw(e,this.K),err:Math.abs(e),signed:e,a:['정답',q+'%'],b:['내 답',me.toFixed(1)+'%'],
        note:Math.abs(e)<.05?'정확히 그 지점이에요':Math.abs(e).toFixed(1)+'%p '+(e>0?'오른쪽':'왼쪽')+'으로 벗어났어요'});
    });
  }
};

/* ---------- 종목 2. 박자 ---------- */
const SPAN=8,GAP=.6;
function makeBeats(n){
  for(;;){
    const t=[R(.7,2),R(6,7.7),...Array.from({length:n-2},()=>R(1.2,7))].sort((a,b)=>a-b);
    if(t.every((v,i)=>!i||v-t[i-1]>=GAP))return t;
  }
}
/* 순서를 지키면서 점수 합이 가장 커지도록 정답과 터치를 짝짓는다. 놓친 박은 null */
function align(T,P,k){
  const n=T.length,m=P.length,S=Array.from({length:n+1},()=>Array(m+1).fill(0));
  for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)S[i][j]=Math.max(S[i+1][j],S[i][j+1],raw(P[j]-T[i],k)+S[i+1][j+1]);
  const out=[];let i=0,j=0;
  while(i<n){
    if(j<m&&S[i][j]===raw(P[j]-T[i],k)+S[i+1][j+1]){out.push(P[j]);i++;j++}
    else if(j<m&&S[i][j]===S[i][j+1])j++;
    else{out.push(null);i++}
  }
  return out;
}
const beat={
  id:'beat',name:'박자',K:.4,fmt:v=>v.toFixed(2)+'초',mark:'🥁',hold:3200,
  bias:m=>Math.abs(m)<.04?'빠르지도 늦지도 않아요':m>0?'박자보다 살짝 늦게 누르는 편이에요':'박자보다 살짝 서두르는 편이에요',
  play(){
    const n=RI(3,5),T=makeBeats(n),P=[];
    ask(n+'박','번쩍인 순간에 똑같이 누르세요');
    hint('8초 동안 '+n+'번 번쩍여요. 준비되면 시작!');
    area.innerHTML=`<div class="mid"><button class="pad" id="pad">시작</button><div class="pips">${'<i></i>'.repeat(n)}</div></div>`;
    const pad=$('#pad'),pips=[...area.querySelectorAll('.pips i')];
    const say=(t,num)=>{pad.firstChild.nodeValue=t;pad.classList.toggle('num',!!num)};
    const hit=i=>{
      pad.classList.add('hit');pips[i].classList.add('on');
      const w=document.createElement('span');w.className='wave';pad.appendChild(w);
      later(()=>pad.classList.remove('hit'),200);later(()=>w.remove(),600);
    };
    const count=k=>{
      phase='count';pad.classList.remove('on');pips.forEach(p=>p.classList.remove('on'));
      hint('3, 2, 1이 끝나면 시간이 흐르기 시작해요');
      if(k){say(String(k),1);later(()=>count(k-1),1000);return}
      phase='play';say('누르세요');pad.classList.add('on');hint('화면 어디를 눌러도 돼요');
      const t0=performance.now();let over=false;
      const end=()=>{if(over)return;over=true;finish()};
      H.press=e=>{
        const t=(stamp(e)-t0)/1000;
        if(over||t<0||P.length>=n||(P.length&&t-P[P.length-1]<.12))return;
        P.push(t);hit(P.length-1);if(P.length===n)later(end,700);
      };
      later(end,(SPAN+1)*1000);
    };
    pad.onclick=()=>{
      if(phase!=='ask')return;
      phase='demo';say('준비');hint('아직 누르지 말고 보기만 하세요');
      later(()=>{
        say('보세요');pad.classList.add('on');
        const t0=performance.now();let i=0;
        frames(now=>{const t=(now-t0)/1000;if(i<n&&t>=T[i])hit(i++);if(t>=SPAN){count(3);return false}});
      },1000);
    };
    const finish=()=>{
      const M=align(T,P,this.K),D=M.map((p,i)=>p==null?null:p-T[i]),ok=D.filter(d=>d!=null),miss=n-ok.length;
      const X=v=>clamp(v/(SPAN+1))*100;
      area.innerHTML=`<div class="tl"><span style="top:0">정답</span><span style="bottom:0">나</span><svg viewBox="0 0 100 132" preserveAspectRatio="none">${[36,96].map(y=>`<path d="M0 ${y}H100" stroke="#151517" stroke-width="3" vector-effect="non-scaling-stroke"/>`).join('')}${M.map((p,i)=>p==null?'':`<path d="M${X(T[i])} 36L${X(p)} 96" stroke="#fff" stroke-width="4" vector-effect="non-scaling-stroke"/>`).join('')}</svg>${T.map(t=>`<b style="left:${X(t)}%"></b>`).join('')}${P.map(p=>`<b class="me" style="left:${X(p)}%"></b>`).join('')}</div>`;
      const err=ok.length?mean(ok.map(Math.abs)):null,m=ok.length?mean(ok):0;
      done({sc:mean(D.map(d=>d==null?0:raw(d,this.K))),err,signed:ok.length?m:null,
        a:['맞춘 박자',ok.length+' / '+n],b:['평균 오차',err==null?'없음':err.toFixed(2)+'초'],
        note:miss?miss+'박을 놓쳤어요. 놓친 박은 0점이에요':Math.abs(m)<.04?'빠르지도 늦지도 않았어요':'평균 '+Math.abs(m).toFixed(2)+'초 '+(m>0?'늦었어요':'빨랐어요')});
    };
  }
};

/* ---------- 종목 3. 시간 ---------- */
const time={
  id:'time',name:'시간',K:.12,fmt:v=>(v*100).toFixed(v<.1?1:0)+'%',mark:'⏱️',
  bias:m=>Math.abs(m)<.02?'속시계가 거의 정확해요':m>0?'속시계가 느려요. 실제보다 늦게 멈추는 편이에요':'속시계가 빨라요. 실제보다 일찍 멈추는 편이에요',
  play(){
    const q=RI(6,20)/2;let t0=null;
    ask(q.toFixed(1)+'초','속으로 세다가 '+q.toFixed(1)+'초에 정지하세요');
    hint('시계는 보여주지 않아요');
    area.innerHTML='<div class="mid"><button class="go" id="go">시작</button></div>';
    const go=$('#go');
    H.press=(e,onBtn)=>{
      if(t0==null&&!onBtn)return; // 멈출 때는 화면 어디를 눌러도 된다
      const now=stamp(e);
      if(t0==null){t0=now;phase='run';go.textContent='정지';go.classList.add('stop');hint('속으로 세는 중');later(()=>stop(q*3),q*3000);return}
      if(now-t0<250)return;
      stop((now-t0)/1000);
    };
    const stop=t=>{
      if(phase!=='run')return;
      const d=t-q,W=Math.max(t,q);
      area.innerHTML=`<div class="bars"><div style="width:${q/W*100}%"><span>정답</span><span>${q.toFixed(2)}초</span></div><div style="width:${t/W*100}%"><span>나</span><span>${t.toFixed(2)}초</span></div></div>`;
      done({sc:raw(d/q,this.K),err:Math.abs(d/q),signed:d/q,a:['정답',q.toFixed(1)+'초'],b:['내 답',t.toFixed(2)+'초'],
        note:Math.abs(d)<.005?'소수점 둘째 자리까지 똑같아요':Math.abs(d).toFixed(2)+'초 '+(d>0?'늦게':'일찍')+' 멈췄어요'});
    };
  }
};

/* ---------- 종목 4. 개수 ---------- */
const MAXN=120,FLASH=800;
function scatter(n,w,h,r){
  const p=[],pad=r+6;let gap=2*r+4,tries=0;
  while(p.length<n){
    const x=R(pad,w-pad),y=R(pad,h-pad);
    if(p.every(o=>Math.hypot(o[0]-x,o[1]-y)>=gap))p.push([x,y]);
    else if(++tries%400===0)gap*=.95;
  }
  return p;
}
const count={
  id:'count',name:'개수',K:.2,fmt:v=>(v*100).toFixed(0)+'%',mark:'🔢',
  bias:m=>Math.abs(m)<.04?'많게도 적게도 보지 않아요':m>0?'실제보다 많게 보는 편이에요':'실제보다 적게 보는 편이에요',
  play(){
    const q=RI(20,100);let v=null;
    ask('몇 개?','점이 0.8초만 나타났다 사라져요');
    hint('세지 말고 한눈에 어림하세요');
    area.innerHTML='<div class="mid"><button class="go" id="go">시작</button></div>';
    const w=area.clientWidth,h=area.clientHeight,r=R(.011,.019)*Math.min(w,440),dots=scatter(q,w,h,r);
    const svg=`<svg class="full" viewBox="0 0 ${w} ${h}">${dots.map(d=>`<circle cx="${d[0].toFixed(1)}" cy="${d[1].toFixed(1)}" r="${r.toFixed(1)}" fill="#151517"/>`).join('')}</svg>`;
    $('#go').onclick=()=>{
      if(phase!=='ask')return;
      phase='flash';hint('가운데를 보세요');
      area.innerHTML='<div class="mid"><span class="big" style="font-size:44px">+</span></div>';
      later(()=>{
        area.innerHTML=svg;let t0=null;
        frames(now=>{t0??=now;if(now-t0<FLASH)return;input();return false});
      },900);
    };
    const input=()=>{
      phase='ask';ask('몇 개?','방금 본 점은 모두 몇 개였을까요?');hint('막대를 끌어서 개수를 정하세요');
      area.innerHTML='<div class="mid" style="bottom:70px"><span class="big cnt" id="cnt">?</span></div><div class="sl"><button id="mi" aria-label="하나 빼기">−</button><div class="tr" id="tr" tabindex="0" role="slider" aria-label="개수" aria-valuemin="0" aria-valuemax="120"></div><button id="pl" aria-label="하나 더하기">+</button></div>';
      const tr=$('#tr');
      const put=x=>{v=clamp(Math.round(x),1,MAXN);$('#cnt').textContent=v;tr.innerHTML=`<i style="left:${v/MAXN*100}%"></i>`;tr.setAttribute('aria-valuenow',v);armed()};
      H.drag=e=>{const b=tr.getBoundingClientRect();put((e.clientX-b.left)/b.width*MAXN)};
      H.nudge=d=>put((v??60)+d);
      $('#mi').onclick=()=>H.nudge&&H.nudge(-1);$('#pl').onclick=()=>H.nudge&&H.nudge(1);
      confirmWith(()=>{
        const d=v-q;area.innerHTML=svg;ask(q+'개','실제로는 이만큼이었어요');
        done({sc:raw(d/q,this.K),err:Math.abs(d/q),signed:d/q,a:['정답',q+'개'],b:['내 답',v+'개'],
          note:d?Math.abs(d)+'개 '+(d>0?'많게':'적게')+' 봤어요 (오차 '+Math.round(Math.abs(d/q)*100)+'%)':'하나도 안 틀렸어요'});
      });
    };
  }
};

/* ---------- 종목 5. 각도 (12시가 0°, 시계 방향) ---------- */
const xy=(a,r)=>{const t=(a-90)*Math.PI/180;return (150+r*Math.cos(t)).toFixed(2)+' '+(150+r*Math.sin(t)).toFixed(2)};
const wedge=(a,r)=>a<.5?'':`M150 150L${xy(0,r)}A${r} ${r} 0 ${a>180?1:0} 1 ${xy(a,r)}z`;
const angle={
  id:'angle',name:'각도',K:8,fmt:v=>v.toFixed(1)+'°',mark:'📐',
  bias:m=>Math.abs(m)<1.5?'넘치지도 모자라지도 않아요':m>0?'목표보다 더 돌리는 편이에요':'목표보다 덜 돌리는 편이에요',
  play(){
    let q;do q=RI(10,350);while([90,180,270].some(c=>Math.abs(q-c)<3));
    let a=0;
    ask(q+'°','맨 위(0°)부터 시계 방향으로 돌리세요');
    hint('다이얼을 잡고 돌리세요');
    const face=inner=>`<svg class="full" id="dial" viewBox="0 0 300 300" tabindex="0" role="slider" aria-label="각도 다이얼" aria-valuetext="직접 보고 맞추세요"><circle cx="150" cy="150" r="132" fill="#fff"/>${inner}<circle cx="150" cy="150" r="10" fill="#151517"/></svg>`;
    const hand=(v,ext='')=>`<path d="M150 150L${xy(v,118)}" stroke="#151517" stroke-width="7" stroke-linecap="round" ${ext}/>`;
    const zero=`<path d="M150 150V18" stroke="#151517" stroke-width="3" stroke-dasharray="3 7"/>`;
    const knob=v=>{const [x,y]=xy(v,118).split(' ');return `<circle cx="${x}" cy="${y}" r="16" fill="#151517" stroke="#fff" stroke-width="4"/>`};
    area.innerHTML='<div id="dw" style="position:absolute;inset:6px 0 12px"></div>';
    const dw=$('#dw');
    const draw=()=>dw.innerHTML=face(`<path d="${wedge(a,132)}" fill="#35c1dc" opacity=".55"/>`+zero+hand(a)+knob(a));
    draw();
    const put=v=>{a=((Math.round(v)%360)+360)%360;draw();armed()};
    H.drag=e=>{
      const r=dw.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;
      if(Math.hypot(x,y)>10)put(Math.atan2(y,x)*180/Math.PI+90);
    };
    H.nudge=d=>put(a+d);
    confirmWith(()=>{
      const d=((a-q+540)%360)-180;
      dw.innerHTML=face(`<path d="${wedge(q,132)}" fill="#0b6f86"/>`+zero+`<path d="M150 150L${xy(q,132)}" stroke="#ffd02b" stroke-width="8" stroke-linecap="round"/>`+hand(a)+knob(a));
      done({sc:raw(d,this.K),err:Math.abs(d),signed:d,a:['정답',q+'°'],b:['내 답',a+'°'],note:d?Math.abs(d)+'° '+(d>0?'더':'덜')+' 돌렸어요':'1°도 안 틀렸어요'});
    });
  }
};

const GAMES=[ratio,beat,time,count,angle],BY=Object.fromEntries(GAMES.map(g=>[g.id,g]));
const label=m=>m==='all'?'5문항 도전':BY[m].name+' 연습 3판';

/* ---------- 등급 ---------- */
const TIERS=[
  [93,'인간 계측기','자, 시계, 각도기를 몸에 넣고 다니는 수준이에요. 정말 드문 감각입니다.'],
  [85,'초정밀 센서','눈대중이 곧 측정값. 주변에서 “대충 봐줘”를 자주 부탁받을 감각이에요.'],
  [75,'감각 장인','어림이 거의 빗나가지 않아요. 감으로 일해도 믿음이 가는 타입입니다.'],
  [62,'눈치 백단','큰 흐름은 정확히 잡아요. 마지막 한 끗만 다듬으면 장인입니다.'],
  [48,'평범한 감','대부분의 사람과 비슷한 수준이에요. 한 번 더 하면 확 달라질지도 몰라요.'],
  [30,'감 잃은 날','오늘은 감각이 살짝 졸고 있네요. 몸을 풀고 다시 도전해 보세요.'],
  [0,'자유로운 영혼','숫자에 얽매이지 않는 삶. 그것도 하나의 감각입니다.']
];
const tierOf=s=>TIERS.find(t=>s>=t[0]);
const verdictOf=s=>s>=90?'완벽에 가까워요':s>=75?'아주 좋아요':s>=55?'괜찮아요':s>=35?'조금 아깝네요':'꽤 멀었어요';
const sq=s=>s>=85?'🟩':s>=65?'🟨':s>=45?'🟧':'🟥';

/* ---------- 저장 ---------- */
const store={get(k,d){try{const v=localStorage.getItem('asg.'+k);return v==null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{localStorage.setItem('asg.'+k,JSON.stringify(v))}catch(e){}}};
const nick=$('#nick');
let defName=store.get('defName',null);
if(!defName){defName='플레이어'+RI(1000,9999);store.set('defName',defName)}
nick.value=store.get('name',defName);
nick.addEventListener('input',()=>store.set('name',nick.value));
const getName=()=>(nick.value.trim()||defName).slice(0,12);
const bests=store.get('best',{});
function renderBests(){document.querySelectorAll('[data-best]').forEach(el=>{const b=bests[el.dataset.best];el.textContent=(el.dataset.pre||'')+(b!=null?'최고 '+b.toFixed(1)+'점':'기록 없음')})}
renderBests();

/* ---------- 화면 ---------- */
let screen='home';
const show=id=>{screen=id;for(const s of ['home','game','result'])$('#'+s).hidden=s!==id;window.scrollTo(0,0)};
let toastT;
function toast(msg){const t=$('#toast');t.textContent=msg;t.hidden=false;clearTimeout(toastT);toastT=setTimeout(()=>t.hidden=true,2800)}
{
  let s='';for(const [x,y] of [[120,20],[148,28],[134,48],[158,56],[112,66],[142,76],[86,82],[116,92],[160,90],[58,94],[90,108],[136,104],[30,108],[62,120],[112,122],[154,122],[38,134],[86,134],[134,132]])s+=`<circle cx="${x}" cy="${y}" r="8.5" fill="#151517"/>`;
  $('#artDots').innerHTML=s;
  $('#how').innerHTML=GAMES.map(g=>`<tr><th scope="row">${g.name}</th>${[90,75,50].map(p=>{const e=errAt(p,g.K);return `<td>${g===time||g===count?Math.round(e*100)+'%':g===beat?e.toFixed(1)+'초':g===angle?Math.round(e)+'°':e.toFixed(1)+'%p'}</td>`}).join('')}</tr>`).join('');
}

/* ---------- 진행 ---------- */
function start(mode){
  run={mode,queue:mode==='all'?GAMES:Array(3).fill(BY[mode]),recs:[]};
  $('#dots').innerHTML=run.queue.map(()=>'<i></i>').join('');
  show('game');next();
}
function next(){
  tok++;clearTimeout(autoT);H={};submit=null;drag=false;phase='ask';
  const i=run.recs.length,g=run.queue[i];
  $('#game').className='g-'+g.id;
  $('#rd').innerHTML=`${g.name} <small>${i+1} / ${run.queue.length}</small>`;
  document.querySelectorAll('#dots i').forEach((d,k)=>d.classList.toggle('on',k<=i));
  $('#tot').textContent=i?'평균 '+mean(run.recs.map(r=>r.sc)).toFixed(1)+'점':'';
  $('#pickRow').hidden=false;$('#reveal').hidden=true;$('#ok').hidden=true;
  g.play();
}
function done(r){
  tok++;phase='reveal';H={};submit=null;drag=false;revealAt=performance.now();
  const g=run.queue[run.recs.length];
  r.sc=Math.round(r.sc);r.g=g;run.recs.push(r);
  for(const [el,p] of [['#cA',r.a],['#cB',r.b]]){const s=document.createElement('small');s.textContent=p[0];$(el).replaceChildren(s,p[1])}
  const s=document.createElement('small');s.textContent='점수';$('#cS').replaceChildren(s,String(r.sc));
  const n=document.createElement('span');n.textContent='· '+r.note;$('#vd').replaceChildren(verdictOf(r.sc)+' ',n);
  $('#pickRow').hidden=true;$('#reveal').hidden=false;
  $('#tot').textContent='평균 '+mean(run.recs.map(r=>r.sc)).toFixed(1)+'점';
  const hold=g.hold||2200,b=$('#autoBar');
  b.style.setProperty('--t',hold+'ms');b.style.animation='none';void b.offsetWidth;b.style.animation='';
  autoT=setTimeout(advance,hold);
}
function advance(){if(phase!=='reveal')return;clearTimeout(autoT);run.recs.length<run.queue.length?next():finish()}
const skip=()=>{if(performance.now()-revealAt>400)advance()};

let drag=false;
stage.addEventListener('pointerdown',e=>{
  if(phase==='reveal'){skip();return}
  const btn=e.target.closest('button');
  if(H.press){H.press(e,!!btn);return}
  if(btn||!H.drag)return;
  drag=true;try{stage.setPointerCapture(e.pointerId)}catch(_){}
  H.drag(e);
});
stage.addEventListener('pointermove',e=>{if(drag&&H.drag)H.drag(e)});
for(const t of ['pointerup','pointercancel'])stage.addEventListener(t,()=>drag=false);
stage.addEventListener('contextmenu',e=>e.preventDefault());
$('#reveal').addEventListener('click',skip);
$('#ok').addEventListener('click',()=>{if(submit&&!$('#ok').disabled)submit()});
const goHome=()=>{tok++;clearTimeout(autoT);phase='';H={};submit=null;show('home')};
$('#quit').addEventListener('click',goHome);
document.addEventListener('keydown',e=>{
  if($('#game').hidden||document.activeElement===$('#quit'))return;
  const go=e.key==='Enter'||e.key===' ';
  if(go&&phase==='reveal'){e.preventDefault();skip();return}
  if(go&&H.press){e.preventDefault();if(!e.repeat)H.press(e,true);return}
  if(H.nudge&&/^Arrow/.test(e.key)){e.preventDefault();H.nudge(/Right|Up/.test(e.key)?1:-1);return}
  if(e.key==='Enter'&&submit&&!$('#ok').disabled&&!(document.activeElement&&document.activeElement.closest('.sl button'))){e.preventDefault();submit()}
});
/* 시간을 재는 도중 화면을 벗어나면 그 문제만 다시 낸다 */
document.addEventListener('visibilitychange',()=>{if(document.hidden&&['demo','count','play','run','flash'].includes(phase)){next();toast('화면을 벗어나서 이 문제를 새로 냈어요')}});
document.querySelectorAll('[data-play]').forEach(b=>b.addEventListener('click',()=>start(b.dataset.play)));

/* ---------- 결과 ---------- */
let lastShare='',resMode='all';
function finish(){
  phase='';tok++;
  const {mode,recs}=run,avg=Math.round(mean(recs.map(r=>r.sc))*10)/10,t=tierOf(avg);
  $('#rMode').textContent=label(mode);
  $('#rNum').innerHTML=avg.toFixed(1)+'<small>점</small>';
  $('#rTier').textContent=t[1];$('#rDesc').textContent=t[2];
  $('#cols').innerHTML=recs.map((r,i)=>{const low=r.sc<76;return `<div class="g-${r.g.id}"><b><i style="height:${r.sc}%"></i><span style="${low?`bottom:calc(${r.sc}% + 8px)`:`top:calc(${100-r.sc}% + 10px);color:var(--gi)`}">${r.sc}</span></b>${mode==='all'?r.g.name:i+1+'판'}</div>`}).join('');
  const facts=[];
  const top=recs.reduce((a,r)=>r.sc>a.sc?r:a),low=recs.reduce((a,r)=>r.sc<a.sc?r:a);
  if(mode==='all'){
    if(top.sc>low.sc)facts.push(['강한 감각',top.g.name+' '+top.sc+'점'],['약한 감각',low.g.name+' '+low.sc+'점']);
    recs.forEach(r=>facts.push([r.g.name,r.a.join(' ')+', '+r.b.join(' ')]));
  }else{
    const g=BY[mode],es=recs.filter(r=>r.err!=null),ss=recs.filter(r=>r.signed!=null);
    if(es.length)facts.push(['평균 오차',g.fmt(mean(es.map(r=>r.err)))]);
    if(ss.length)facts.push(['경향',g.bias(mean(ss.map(r=>r.signed)))]);
    facts.push(['베스트 판',top.sc+'점, '+top.a.join(' ')+' / '+top.b.join(' ')]);
  }
  $('#facts').replaceChildren(...facts.map(([k,v])=>{const li=document.createElement('li'),b=document.createElement('b'),s=document.createElement('span');b.textContent=k;s.textContent=v;li.append(b,s);return li}));
  lastShare='🎯 절대감각 챌린지 · '+label(mode)+'\n'+avg.toFixed(1)+'점 「'+t[1]+'」\n'+(mode==='all'?recs.map(r=>r.g.mark+' '+r.g.name+' '+sq(r.sc)+' '+r.sc).join('\n'):recs.map(r=>sq(r.sc)).join(''))+'\n너도 도전해 봐!'+(SHARE_URL?'\n'+SHARE_URL:'');
  const prev=bests[mode],isBest=prev==null||avg>prev;
  if(isBest){bests[mode]=avg;bestAt[mode]=Date.now();store.set('best',bests);store.set('bestAt',bestAt);renderBests()}
  resMode=mode;
  $('#myRec').textContent=isBest&&prev!=null?'최고 기록 경신! '+rankName(mode)+' '+prev.toFixed(1)+' → '+avg.toFixed(1)+'점':'내 '+rankName(mode)+' 최고 기록 '+bests[mode].toFixed(1)+'점';
  $('#resLoad').textContent=rankName(mode)+' TOP 3 확인하기';
  $('#resRank').hidden=true;$('#resRank').textContent='';$('#cmpTop').textContent='';
  show('result');syncUpload(isBest);
}
$('#again').addEventListener('click',()=>start(run.mode));
$('#toHome').addEventListener('click',goHome);

/* ---------- 공유 ---------- */
async function copyText(text){
  try{if(native){await Clipboard.write({string:text});return true}await navigator.clipboard.writeText(text);return true}catch(e){return false}
}
async function shareSheet(){
  if(native){try{await Share.share({title:'절대감각 결과',text:lastShare,dialogTitle:'결과 공유하기'})}catch(e){}return}
  if(navigator.share){try{await navigator.share({text:lastShare});return}catch(e){if(e&&e.name==='AbortError')return}}
  toast(await copyText(lastShare)?'결과를 복사했어요':'복사하지 못했어요');
}
$('#shKakao').addEventListener('click',async()=>{
  if(native){try{const r=await DirectShare.kakao({text:lastShare});if(r&&r.ok)return;toast('카카오톡이 없어서 공유 창을 열어요')}catch(e){}}
  shareSheet();
});
$('#shSms').addEventListener('click',async()=>{
  if(native){try{const r=await DirectShare.sms({text:lastShare});if(r&&r.ok)return}catch(e){}}
  shareSheet();
});
$('#shMore').addEventListener('click',shareSheet);

/* ---------- 랭킹 ----------
   내 기록은 이 폰(localStorage)에 저장. 서버에는 최고 기록을 깼을 때만 올리고, 랭킹은 버튼을 눌렀을 때만 1~3위를 읽는다. */
const MODES=['all',...GAMES.map(g=>g.id)];
const rankName=m=>m==='all'?'종합':BY[m].name;
const rank=createRank();
const bestAt=store.get('bestAt',{});
let homeTab='all';
const topCache={}; // 종목별 마지막으로 불러온 1~3위
$('#tabs').innerHTML=MODES.map(m=>`<button role="tab" data-t="${m}" aria-selected="${m==='all'}">${rankName(m)}</button>`).join('');

function myRecord(){
  const r={name:getName()};
  for(const m of MODES)if(typeof bests[m]==='number'){r['b_'+m]=bests[m];r['d_'+m]=bestAt[m]||Date.now()}
  return r;
}
// 최고 기록 경신, 닉네임 변경, 지난번 실패분이 있을 때만 올린다
async function syncUpload(isBest){
  if(!rank.enabled)return;
  const rec=myRecord();
  if(!MODES.some(m=>'b_'+m in rec))return;
  if(!isBest&&!store.get('pending',false)&&store.get('upName',null)===rec.name)return;
  try{
    await rank.upload(rec);
    store.set('pending',false);store.set('upName',rec.name);
    for(const m of MODES)topCache[m]=null; // 순위가 바뀌었을 수 있으니 다음엔 새로 읽기
  }catch(e){
    store.set('pending',true);
    if(screen==='result')$('#cmpTop').textContent='랭킹에 올리지 못했어요. 다음 판에 다시 시도할게요.';
  }
}
const msgRow=(el,t)=>{const li=document.createElement('li');li.className='msg';li.textContent=t;el.replaceChildren(li)};
function drawTop(el,m,list){
  if(!list.length){msgRow(el,'아직 '+rankName(m)+' 기록이 없어요. 첫 번째 주인공이 되어 보세요!');return}
  const me=rank.uid();
  el.replaceChildren(...list.map((r,i)=>{
    const v=Number(r['b_'+m])||0,li=document.createElement('li'),n=document.createElement('span'),w=document.createElement('span'),t=document.createElement('small'),s=document.createElement('span');
    if(r.id===me)li.className='me';
    n.className='n';n.textContent=i+1;
    w.className='who';w.textContent=String(r.name||'익명').slice(0,12)+(r.id===me?' (나)':'');t.textContent=tierOf(clamp(v,0,100))[1];w.append(t);
    s.className='sc';s.textContent=v.toFixed(1);li.append(n,w,s);return li;
  }));
}
async function loadTop(m,el,btn){
  el.hidden=false;
  if(!rank.enabled){msgRow(el,'랭킹 서버가 연결되지 않았어요.');return null}
  btn.disabled=true;const text=btn.textContent;btn.textContent='불러오는 중…';
  try{
    const list=await rank.top(m);
    topCache[m]={list,at:new Date()};drawTop(el,m,list);return list;
  }catch(e){
    msgRow(el,e&&e.code==='permission-denied'?'랭킹 서버가 아직 준비되지 않았어요.':'랭킹을 불러오지 못했어요. 인터넷 연결을 확인해 주세요.');return null;
  }finally{btn.disabled=false;btn.textContent=text}
}
const hhmm=d=>String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');
function renderHomeRank(){
  const el=$('#homeRank'),c=topCache[homeTab];
  if(c){drawTop(el,homeTab,c.list);$('#homeAt').textContent=hhmm(c.at)+' 기준';$('#homeLoad').textContent='새로고침'}
  else{msgRow(el,'불러오기를 누르면 '+rankName(homeTab)+' 1~3위를 보여줘요.');$('#homeAt').textContent='';$('#homeLoad').textContent='불러오기'}
}
$('#homeLoad').addEventListener('click',async()=>{const m=homeTab;if(await loadTop(m,$('#homeRank'),$('#homeLoad'))||homeTab!==m)renderHomeRank()});
$('#tabs').addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  homeTab=b.dataset.t;document.querySelectorAll('#tabs button').forEach(x=>x.setAttribute('aria-selected',x===b));renderHomeRank();
});
$('#resLoad').addEventListener('click',async()=>{
  const m=resMode,list=await loadTop(m,$('#resRank'),$('#resLoad'));
  if(!list||m!==resMode)return;
  $('#resLoad').textContent=rankName(m)+' TOP 3 새로고침';
  const mine=bests[m],me=rank.uid(),third=list.length>=3?Number(list[2]['b_'+m]):null;
  $('#cmpTop').textContent=list.some(r=>r.id===me)?'TOP 3 안에 들었어요!'
    :third==null||mine>third?'내 기록이 TOP 3 수준이에요. 등록되는 대로 순위에 반영돼요.'
    :'3위까지 '+Math.max(.1,third-mine).toFixed(1)+'점 남았어요.';
  if(homeTab===m)renderHomeRank();
});
renderHomeRank();
nick.addEventListener('change',()=>syncUpload(false));

/* ---------- 안드로이드 ---------- */
if(native){
  App.addListener('backButton',()=>{if(screen==='home')App.exitApp();else goHome()});
  const dark=window.matchMedia('(prefers-color-scheme: dark)');
  const setBar=()=>StatusBar.setStyle({style:dark.matches?Style.Dark:Style.Light}).catch(()=>{});
  setBar();dark.addEventListener('change',setBar);
}
