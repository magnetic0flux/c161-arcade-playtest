"use strict";
(() => {
  const app=document.getElementById("study"), code=(new URLSearchParams(location.search).get("p")||"").toUpperCase();
  const retestEnrollment=app.querySelector("#retest-enrollment");
  const retest=retestEnrollment!==null;
  const chinese=code==="P04" ? window.playtestZh : null;
  const message=s=>chinese ? chinese.text(s) : s;
  if(chinese){
    document.documentElement.lang="zh-CN";
    document.title="小游戏试玩";
    chinese.translate(document.body);
    // Native browser validation can otherwise be displayed in the device language.
    app.addEventListener("invalid",ev=>{
      const control=ev.target;
      if(control.validity.valueMissing){
        control.setCustomValidity(control.type==="checkbox"?"请勾选此项后继续。":control.tagName==="SELECT"?"请选择一项。":"请填写此项。");
      }else if(control.validity.rangeOverflow||control.validity.rangeUnderflow||control.validity.stepMismatch||control.validity.badInput){
        control.setCustomValidity("请输入符合页面要求的数字。");
      }
    },true);
    app.addEventListener("input",ev=>{if(ev.target.setCustomValidity)ev.target.setCustomValidity("");});
    app.addEventListener("change",ev=>{if(ev.target.setCustomValidity)ev.target.setCustomValidity("");});
  }
  const names={"water-sort":"Water Sort","gem-match":"Gem Match","2048":"2048","retroban":"Retroban"};
  const games={
    "water-sort":["Try at least 5 deliberate pours, or finish the first level if that comes first. Select a source tube and then a destination. Count each attempted pour once.",5],
    "gem-match":["Play one full round until the game ends, or stop at 12 minutes of active game time, whichever comes first. Count each attempted swap once. At the end, note the number of moves remaining if shown. Exclude any time away from the game.",1],
    "2048":["Try at least 8 directional slides, or stop at the first win or game-over screen. Count each intentional arrow-key press or swipe once.",8],
    "retroban":["Click to start. Before your first move, open the game’s own Help with H or ?, read it, then close it. Try at least 8 deliberate movement steps, or complete the first level if that comes first. Count each intentional step once.",8]
  };
  const questions=[
    ["engagement","How engaging was this version?","Not at all engaging","Extremely engaging"],
    ["functionality","How well did this version function while you played?","Very poorly","Extremely well"],
    ["willingness_to_continue","How willing would you be to keep playing this version?","Not at all willing","Extremely willing"]
  ];
  const headers=["study_id","participant_id","eligibility_confirmed","game","version","assigned_sequence","assigned_order","actual_sequence","actual_order","status","first_opened_utc","last_opened_utc","open_count","recorded_utc","stop_reason","action_attempts","active_minutes","moves_remaining","help_viewed","engagement","functionality","willingness_to_continue"];
  const originalSchedule=window.studySchedules[code];
  const study=retest?"c161-mini-v1-retest":"c161-mini-v1";
  const filePrefix="C161-"+code+(retest?"-retest":"");
  const schedule=!retest?originalSchedule
    :code==="P05"?originalSchedule.filter(([game,version])=>game==="2048"&&version==="A")
    :code==="P06"?originalSchedule.filter(([game])=>game==="retroban")
    :null;
  const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const now=()=>new Date().toISOString();
  const key="c161-playtest:2026-12:"+code+(retest?":retest-1":"");
  let allowStorage=true, state=null;
  const el=id=>document.getElementById(id);
  const finished=r=>r.status==="rated"||r.status==="missing";
  const empty=()=>({id:study,code,eligible:false,rows:schedule.map(([game,version],i)=>({game,version,assigned_sequence:i+1,assigned_order:i%2+1,status:"pending",open_count:0,draft:{}}))});
  function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch{allowStorage=false;}}
  function warn(s){el("error").textContent=message(s);}
  function panel(content){return '<section class="panel">'+content+'</section>';}
  function failmsg(){return '<p id="error" class="alert" role="alert"></p>';}
  function writeFile(name,body,type){
    const url=URL.createObjectURL(new Blob([body],{type}));const a=document.createElement("a");
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function download(){
    const values=r=>({...r,study_id:study,participant_id:code,eligibility_confirmed:state.eligible?"yes":"no"});
    const quote=v=>'"'+String(v??"").replace(/"/g,'""')+'"';
    const columns=chinese ? [...headers,"first_launch_language","last_launch_language","rating_language"] : headers;
    const lines=[columns,...state.rows.map(r=>columns.map(k=>values(r)[k]??""))];
    writeFile(filePrefix+"-ratings.csv","\uFEFF"+lines.map(row=>row.map(quote).join(",")).join("\r\n")+"\r\n","text/csv;charset=utf-8");
  }
  function backup(){writeFile(filePrefix+"-resume.json",JSON.stringify(state,null,2),"application/json");}
  function utilities(){
    return panel('<h2>Save or resume</h2><p>Progress stays in this browser on this computer. Download a CSV when you finish, or at any point if you need to stop.</p><div class="actions"><button type="button" id="csv" class="secondary">Download ratings CSV</button><button type="button" id="backup" class="secondary">Save progress backup</button></div><details style="margin-top:15px"><summary>Restore a saved backup</summary><p>If you changed browser or the local address changed, restore your own progress file. Current completed entries are kept.</p><input id="restore" type="file" accept=".json,application/json" aria-label="Restore your progress backup"><p id="restored" role="status"></p></details>');
  }
  function validBackup(d){
    if(!d||d.id!==study||d.code!==code||typeof d.eligible!=="boolean"||!Array.isArray(d.rows)||d.rows.length!==schedule.length)throw Error("Choose the backup for "+code+(retest?"'s retest":"")+".");
    let pending=false,opens=0;const order={};
    for(let i=0;i<schedule.length;i++){
      const r=d.rows[i],[g,v]=schedule[i];
      if(!r||r.game!==g||r.version!==v||r.assigned_sequence!==i+1||r.assigned_order!==i%2+1||!["pending","started","rated","missing"].includes(r.status))throw Error("The backup does not match your schedule.");
      if(pending&&r.status!=="pending")throw Error("The backup is out of sequence.");
      if(!finished(r))pending=true;
      if(!Number.isInteger(r.open_count)||r.open_count<0)throw Error("Invalid opening count.");
      if(r.open_count>0){
        order[g]=(order[g]||0)+1;
        if(r.actual_sequence!==++opens||r.actual_order!==order[g]||!Number.isFinite(Date.parse(r.first_opened_utc))||!Number.isFinite(Date.parse(r.last_opened_utc)))throw Error("Invalid play order.");
      }
      if(r.status==="rated"&&(!r.open_count||!questions.every(([k])=>Number.isInteger(r[k])&&r[k]>=1&&r[k]<=10)||!passes(g,r)))throw Error("Invalid recorded ratings or play details.");
      if(finished(r)&&!Number.isFinite(Date.parse(r.recorded_utc)))throw Error("Invalid recording time.");
    }
    return true;
  }
  function hooks(){
    el("csv").onclick=download;el("backup").onclick=backup;
    if(retest)el("csv").textContent="Download retest CSV";
    if(chinese){
      const input=el("restore");
      const pick=document.createElement("button");
      pick.type="button";pick.className="secondary";pick.textContent="选择进度备份文件";
      pick.onclick=()=>input.click();
      input.before(pick);input.hidden=true;
    }
    el("restore").onchange=async ev=>{
      try{
        const file=ev.target.files[0];if(!file)return;if(file.size>200000)throw Error("Select a playtest progress JSON file.");
        const restored=JSON.parse(await file.text());validBackup(restored);
        for(let i=0;i<schedule.length;i++){
          const cur=state.rows[i],next=restored.rows[i];
          if(finished(cur)&&(!finished(next)||cur.recorded_utc!==next.recorded_utc))throw Error("This backup would replace an existing result. The current recording is still here.");
          if(cur.open_count>0&&!finished(cur)&&next.open_count<cur.open_count)throw Error("This backup predates your current game opening.");
        }
        state=restored;save();render();
      }catch(e){el("restored").textContent=chinese&&e instanceof SyntaxError?"文件格式有误，请选用从本页下载的进度备份（JSON）。":message(e.message);}
    };
  }
  function passes(g,r){
    if(!Number.isInteger(r.action_attempts)||r.action_attempts<1)return false;
    if(retest&&g==="retroban"&&r.help_viewed!=="yes")return false;
    if(r.stop_reason==="natural_end")return true;
    if(g==="gem-match")return r.stop_reason==="active_time_cap"&&Number.isFinite(r.active_minutes)&&r.active_minutes>=12;
    return r.stop_reason==="target_reached"&&r.action_attempts>=games[g][1];
  }
  function enrol(){
    if(retest){
      app.innerHTML=panel(retestEnrollment.innerHTML)+utilities();
      el("retest-games").textContent=code==="P05"?"P05 · Play only 2048 version A.":"P06 · Play Retroban version A, then version B.";
      el("enrol").onsubmit=e=>{e.preventDefault();state.eligible=true;save();render();};hooks();return;
    }
    app.innerHTML=panel('<h1>Your mini-game playtest</h1><p>You will play four short games, two versions of each, in the order shown. Please use a computer with a keyboard, the same browser for both versions, and your own impressions. Allow roughly 30–45 minutes, with breaks between versions.</p><p>Each game opens in its own tab. Return here after playing and rate it before opening the next version. Your code is <b>'+code+'</b>. Your name is not entered into this site. The student organizer will separately list participant names in the private course form.</p><form id="enrol"><label><input id="eligible" type="checkbox" required>I am someone other than the submitting student and I have never played either of the two study versions of any of these four games.</label><label><input id="consent" type="checkbox" required>I agree to take part and share my ratings with the student for this course project.</label><button>Start my assigned order</button></form><p class="muted">If either statement does not apply, close this page and tell the organizer privately. You may stop at any time.</p>')+utilities();
    el("enrol").onsubmit=e=>{e.preventDefault();state.eligible=true;save();render();};hooks();
  }
  function openGame(r){
    if(!r.open_count){
      r.actual_sequence=1+state.rows.filter(x=>x.open_count>0).length;
      r.actual_order=1+state.rows.filter(x=>x.game===r.game&&x.open_count>0).length;
      r.first_opened_utc=now();
      if(chinese)r.first_launch_language="zh-CN";
    }
    if(chinese)r.last_launch_language="zh-CN";
    r.last_opened_utc=now();r.open_count++;r.status="started";save();
    setTimeout(render,0);
  }
  function ratingForm(r){
    const g=r.game;
    const question=([id,label,low,high])=>'<fieldset><legend>'+label+'</legend><p class="muted">'+(id==="functionality"?"Think about controls, feedback, and problems you encountered. ":"")+'1 = '+low+' · 10 = '+high+'</p><select name="'+id+'" aria-label="'+label+'" required><option value="">Choose 1–10</option>'+Array.from({length:10},(_,i)=>'<option>'+(i+1)+'</option>').join("")+'</select></fieldset>';
    const reasons=g==="gem-match"?'<option value="natural_end">The round ended</option><option value="active_time_cap">I played for 12 active minutes</option>':'<option value="target_reached">I reached the requested number of actions</option><option value="natural_end">The first level or game ended earlier</option>';
    const help=g==="retroban"?'<label><span>Did you view the in-game Help before moving?</span><select name="help_viewed" required><option value="">Choose one</option><option value="yes">Yes</option><option value="attempted_unavailable">I tried but the Help was unavailable</option><option value="no">No</option></select></label>':"";
    const retrospective=g==="2048"&&r.assigned_order===2?["A","B"].map(v=>'<label><span>Thinking back to 2048 version '+v+', did you read the game’s own instructions?</span><select name="help_'+v+'"><option value="unsure">Unsure or prefer not to answer</option><option value="yes">Yes</option><option value="no">No</option></select></label>').join(""):"";
    return panel('<h2>Record this play</h2><form id="ratings"><label><span>Why did you end this version?</span><select name="stop_reason" required><option value="">Choose one</option>'+reasons+'</select></label><label><span>How many deliberate game actions did you attempt? An estimate is fine.</span><input name="action_attempts" type="number" min="1" step="1" max="9999" required></label>'+(g==="gem-match"?'<label><span>Active minutes spent on this round (estimate)</span><input name="active_minutes" type="number" step="0.1" min="0.1" max="60" required></label><label><span>Moves remaining when you stopped, if displayed</span><input name="moves_remaining" type="number" step="1" min="0" max="9999"></label>':'')+questions.map(question).join("")+help+retrospective+failmsg()+'<button>Save ratings and continue</button></form>');
  }
  function missing(r){
    return panel('<details><summary>Could not complete this play?</summary><p>If the game failed or you chose to stop before the requested play, leave its ratings missing. A partial record is useful.</p><form id="missing"><label><span>Reason</span><select name="reason" required><option value="">Choose one</option><option value="technical_issue">Game or controls did not work</option><option value="accessibility">I could not use this game comfortably</option><option value="stopped_early">I chose to stop this play early</option></select></label><button class="secondary">Leave this version unscored and continue</button></form></details>');
  }
  function play(r,i){
    const first=r.status==="pending",g=r.game;
    const url=(chinese?"study/games-zh/":"games/")+g+"/"+r.version+"/";
    const step=retest?'Retest '+(i+1)+' of '+schedule.length:'Play '+(i+1)+' of 8 · '+(i%2===0?'First':'Second')+' version of this game';
    app.innerHTML='<p class="muted">'+step+'</p><progress aria-label="Playtests recorded" max="'+schedule.length+'" value="'+i+'"></progress>'+
      panel('<h1>'+names[g]+' · Version '+r.version+'</h1><p class="callout">'+games[g][0]+'</p><p>After playing, close the game tab and return here to record your own experience.</p><a id="launch" class="button" target="_blank" rel="noopener noreferrer" href="'+url+'">'+(first?"Open game":"Open a fresh game tab")+'</a>'+(first?'':'<p class="muted">If the game is already open, continue in that tab. Opening again starts a fresh play of this version. Report the play you used for your ratings.</p>'))+
      (r.open_count?ratingForm(r):'')+missing(r)+utilities();
    el("launch").onclick=()=>openGame(r);
    const form=el("ratings");
    if(form){
      for(const [k,v] of Object.entries(r.draft||{})){if(form.elements.namedItem(k))form.elements.namedItem(k).value=v;}
      form.oninput=()=>{r.draft=Object.fromEntries(new FormData(form));save();};
      form.onsubmit=ev=>{
        ev.preventDefault();const formdata=Object.fromEntries(new FormData(form));const result={stop_reason:formdata.stop_reason,action_attempts:Number(formdata.action_attempts)};
        for(const k of ["active_minutes","moves_remaining"])if(formdata[k])result[k]=Number(formdata[k]);
        for(const [k] of questions)result[k]=Number(formdata[k]);
        if(g==="retroban"){
          result.help_viewed=formdata.help_viewed;
          if(retest&&result.help_viewed!=="yes"){
            warn("This retest requires reading Help before moving. Start a fresh game and open Help first, or mark this play unscored.");
            return;
          }
        }
        if(!passes(g,result)){warn(g==="gem-match"?"Finish the round or play 12 active minutes. If you stopped earlier, use the unscored option below.":"Complete the requested actions, record an earlier ending, or use the unscored option below.");return;}
        if(g==="2048"&&r.assigned_order===2)for(const x of state.rows.filter(x=>x.game===g&&x.open_count))x.help_viewed=formdata["help_"+x.version]||"unsure";
        if(chinese)result.rating_language="zh-CN";
        Object.assign(r,result,{status:"rated",recorded_utc:now(),draft:{}});save();render();window.scrollTo(0,0);
      };
    }
    el("missing").onsubmit=ev=>{ev.preventDefault();r.stop_reason=new FormData(ev.target).get("reason");r.status="missing";r.recorded_utc=now();r.draft={};save();render();window.scrollTo(0,0);};
    hooks();
  }
  function render(){
    if(!state.eligible)enrol();
    else{
      const i=state.rows.findIndex(r=>!finished(r));
      if(i>=0)play(state.rows[i],i);
      else{
        const n=state.rows.filter(r=>r.status==="rated").length;
        const receipt=retest?'<h1>Your retest is recorded</h1><p>You rated '+n+' of '+schedule.length+(schedule.length===1?' version. ':' versions. ')+(n<schedule.length?'Incomplete plays are marked unscored. ':'')+'Download your retest CSV and send the file privately to the student who invited you.</p>'
          :'<h1>Your playtest is recorded</h1><p>You rated '+n+' of 8 versions. '+(n<8?'The remaining versions are marked missing. ':'')+'Download your ratings CSV and send the file privately to the student who invited you. They will ask for your full name separately.</p>';
        app.innerHTML=panel(receipt)+utilities();hooks();
      }
    }
    if(!allowStorage)app.insertAdjacentHTML("afterbegin",'<p class="notice">This browser is blocking local storage. Save a progress backup before closing or reloading this page.</p>');
    if(chinese)chinese.translate(app);
  }
  if(location.protocol==="file:"){app.innerHTML=panel('<h1>Start the local playtest first</h1><p>Use the launcher in the extracted folder, then enter your participant code in the browser page it opens.</p>');if(chinese)chinese.translate(app);return;}
  if(!schedule){
    if(retest){app.innerHTML=panel('<h1>Open your assigned retest link</h1><p>Use the exact link sent by the organizer.</p>');return;}
    app.innerHTML=panel('<h1>Enter your participant code</h1><p>Use the code from your invitation to open your assigned play order.</p><form id="entry"><label><span>Participant code</span><input name="p" required pattern="[Pp]0[1-6]" maxlength="3" placeholder="P01" autocomplete="off" autocapitalize="characters"></label><button>Open my playtest</button></form>');return;
  }
  el("badge").textContent=message("Participant "+code);
  state=empty();
  let saved=null;
  try{saved=localStorage.getItem(key);}catch{allowStorage=false;}
  try{if(saved){const parsed=JSON.parse(saved);validBackup(parsed);state=parsed;}}
  catch(e){app.innerHTML=panel('<h1>Could not restore local progress</h1><p>'+esc(chinese&&e instanceof SyntaxError?"浏览器里的进度记录无法读取。":message(e.message))+'</p><p>If you already saved a backup, open the same link in a new browser profile and restore your file. Contact the organizer if needed.</p>');if(chinese)chinese.translate(app);return;}
  render();
  window.addEventListener("storage",ev=>{if(ev.key===key&&ev.newValue){try{const s=JSON.parse(ev.newValue);validBackup(s);state=s;render();}catch{/* Keep this tab's valid data. */}}});
})();
