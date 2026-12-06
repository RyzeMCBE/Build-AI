import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
const flags=['castle','walls','roads','crates','trees'];
const status=$('status'), view=$('view'), download=$('download'), form=$('config');
let privateProjects=false,activeJob=null;
let approved=null,busy=false,model=null,lastView=null;
const scene=new THREE.Scene();scene.background=new THREE.Color(0x93b2c7);
const camera=new THREE.PerspectiveCamera(50,1,.1,1200);
camera.position.set(160,100,160);
const renderer=new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));view.append(renderer.domElement);
renderer.shadowMap.enabled=true;renderer.shadowMap.autoUpdate=false;
renderer.shadowMap.type=THREE.PCFSoftShadowMap;
let dirty=true,walking=false;
const controls=new OrbitControls(camera,renderer.domElement);
controls.enableDamping=true;controls.minDistance=1;controls.maxDistance=650;
scene.add(new THREE.HemisphereLight(0xffffff,0x78806c,1.8));
const sun=new THREE.DirectionalLight(0xffffff,1.8);sun.position.set(-80,150,100);scene.add(sun);
sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);sun.shadow.bias=-.0005;scene.add(sun.target);
controls.addEventListener('change',()=>{dirty=true;});
const resize=()=>{dirty=true;const w=view.clientWidth,h=view.clientHeight;if(!w||!h)return;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();};
new ResizeObserver(resize).observe(view);resize();
renderer.setAnimationLoop(()=>{controls.update();if(dirty){renderer.render(scene,camera);dirty=false;}});
const bases=['#000000','#888b90','#777b80','#92724e','#679c43','#e3b82b','#553c2c','#b79a65','#a2a2a0','#42464f','#863c58','#e3dfd6','#a84e40','#75603d','#54813d','#e4a951','#849077','#828282','#94979a','#987449','#584b40','#523549','#484b51','#c3e9ed','#3a7eb7','#92724e','#92724e','#92724e','#92724e','#888b90','#888b90','#92724e','#888b90','#836344','#705232','#715133','#7a7976','#3e3842','#a96450','#667c3b','#d7c38e','#386a59','#4f5558','#733247','#354f52','#58422d','#845c3c','#4d7971'];
// Original pixel patterns, not Mojang assets. UV inset prevents atlas bleeding.
function atlas(){
 const cols=8,rows=6,tile=16,canvas=document.createElement('canvas');canvas.width=cols*tile;canvas.height=rows*tile;
 const ctx=canvas.getContext('2d');
 for(let id=0;id<bases.length;id++){
  const ox=id%cols*tile,oy=Math.floor(id/cols)*tile;ctx.fillStyle=bases[id];ctx.fillRect(ox,oy,tile,tile);
  for(let y=0;y<tile;y++)for(let x=0;x<tile;x++){const v=((x*37+y*73+id*101)^(x*y*13))%9;ctx.fillStyle=v<4?'rgba(0,0,0,.12)':'rgba(255,255,255,.09)';ctx.fillRect(ox+x,oy+y,1,1);}
  if([1,9,16,18,36,37,38,40,41].includes(id)){ctx.fillStyle='rgba(0,0,0,.28)';for(let y=0;y<16;y+=5){ctx.fillRect(ox,oy+y,16,1);for(let x=(y%2)*5;x<16;x+=8)ctx.fillRect(ox+x,oy+y,1,5);}}
  if(id===19){for(let k=0;k<7;k++){ctx.fillStyle=['#794335','#475649','#a38b4d'][k%3];ctx.fillRect(ox+k*2,oy+2,k%2+1,11);}ctx.fillStyle='#61412e';ctx.fillRect(ox,oy+8,16,2);}
  if([2,17].includes(id)){
   for(let k=0;k<10;k++){const x=(k*7)%15,y=(k*11)%15;ctx.fillStyle=k%2?'#686867':'#94958e';ctx.fillRect(ox+x,oy+y,Math.min(16-x,2+k%3),2);}
  }
  if(id===15){for(let k=0;k<14;k++){ctx.fillStyle=k%2?'#fff0aa':'#f6c668';ctx.fillRect(ox+k*7%15,oy+k*11%15,2,2);}}
  if(id===14||id===39){for(let k=0;k<28;k++){ctx.fillStyle=k%3?'#476d39':'#73934b';ctx.fillRect(ox+k*3%15,oy+k*7%15,2,2);}}
  if(id===42){ctx.fillStyle='#888a85';ctx.fillRect(ox+2,oy+2,12,11);ctx.fillStyle='#4d5053';ctx.fillRect(ox+4,oy+4,8,2);}
  if(id===43){ctx.fillStyle='#ad4861';ctx.fillRect(ox+1,oy+1,14,14);ctx.fillStyle='#327979';for(const x of [0,12])for(const y of [0,12])ctx.fillRect(ox+x,oy+y,4,4);}
  if(id===44){ctx.fillStyle='#28424d';ctx.fillRect(ox,oy+4,16,11);ctx.fillStyle='#80536b';ctx.fillRect(ox,oy+1,16,2);}
  if(id===13){ctx.fillStyle='#584831';for(const x of [1,5,9,13])ctx.fillRect(ox+x,oy+x%3,1,13);}
  if(id===33){ctx.fillStyle='#659346';ctx.fillRect(ox,oy,16,4);for(let k=0;k<16;k+=3)ctx.fillRect(ox+k,oy+4,2,k%4);}
  if(id===34){ctx.strokeStyle='#a88a55';for(let k=1;k<8;k+=2)ctx.strokeRect(ox+k,oy+k,15-k*2,15-k*2);}
  if(id===23){ctx.fillStyle='#ebffff';ctx.fillRect(ox+3,oy+5,5,1);ctx.fillRect(ox+5,oy+4,5,1);}
  if([3,6,7,10,25,26,27,28,31].includes(id)){ctx.fillStyle='rgba(0,0,0,.23)';for(let y=0;y<16;y+=4){ctx.fillRect(ox,oy+y,16,1);ctx.fillRect(ox+(y%8?8:2),oy+y,1,4);}}
 }
 const tex=new THREE.CanvasTexture(canvas);tex.magFilter=THREE.NearestFilter;tex.minFilter=THREE.NearestFilter;tex.generateMipmaps=false;tex.colorSpace=THREE.SRGBColorSpace;return tex;
}
const texture=atlas();
const materials=[1,.32,.68].map(opacity=>new THREE.MeshLambertMaterial({
 map:texture,vertexColors:true,transparent:opacity<1,opacity,depthWrite:opacity===1
}));
const cube=[[0,0,0,1,1,1]], post=[.375,0,.375,.625,1,.625];
function shape(id){
 if(id===21)return [[0,0,0,1,.75,1]];
 if(id===22)return [[0,0,0,1,.25,1],[0,.25,0,.125,1,1],[.875,.25,0,1,1,1],[.125,.25,0,.875,1,.125],[.125,.25,.875,.875,1,1]];
 if(id>=25&&id<=28)return [[0,0,0,1,.5,1],[[0,.5,0,1,1,.5],[0,.5,.5,1,1,1],[.5,.5,0,1,1,1],[0,.5,0,.5,1,1]][id-25]];
 if(id===29)return [[0,0,0,1,.5,1]];
 if(id===30)return [[0,.5,0,1,1,1]];
 if(id===31)return [post,[0,.375,.4375,1,.5625,.5625],[0,.75,.4375,1,.9375,.5625]];
 if(id===32)return [[.25,0,.25,.75,1,.75],[0,0,.3125,1,.875,.6875]];
 if(id===24)return [[0,0,0,1,.89,1]];
 return cube;
}
function boxesFor(id){
 if(id===47)return [[.015,0,.06,.08,1,.16],[.015,0,.84,.08,1,.94],...[.14,.4,.66,.9].map(y=>[.01,y,.06,.085,y+.06,.94])];
 if(id===45)return [[.125,0,.125,.875,.25,.875],[.25,.25,.1875,.75,.375,.8125],[.375,.375,.25,.625,.625,.75],[.1875,.625,0,.8125,1,1]];
 if(id===46)return [[.4375,0,.4375,.5625,.875,.5625],[.1875,0,.1875,.5,.125,.5],[.5,0,.1875,.8125,.125,.5],[.34375,0,.5625,.65625,.125,.875]];
 if(id>=33&&id<=36)return shape(id-8).map(([x,y,z,X,Y,Z])=>[x,1-Y,z,X,1-y,Z]);
 if(id===37||id===38)return shape(id===37?31:32).map(([x,y,z,X,Y,Z])=>[z,y,x,Z,Y,X]);
 return shape(id);
}
const shapes=Array.from({length:48},(_,id)=>boxesFor(id));
function tileFor(id,normal){
 if(id===47)return 3;
 if(id===45)return 42;
 if(id===46)return 15;
 if(id===19&&normal[1])return 7;
 if(id===20&&normal[1]>0)return 42;
 if(id===21)return normal[1]>0?43:44;
 if(id>=39)return id-3;
 if(id===37||id===38)return id===37?31:32;
 if(id>=33)return 25;
 if(id===4)return normal[1]===1?4:normal[1]===-1?35:33;
 if(id===13&&normal[1])return 34;
 return id;
}
const faces=[
 [[1,0,0],[[1,0,1],[1,0,0],[1,1,0],[1,1,1]]],
 [[-1,0,0],[[0,0,0],[0,0,1],[0,1,1],[0,1,0]]],
 [[0,1,0],[[0,1,1],[1,1,1],[1,1,0],[0,1,0]]],
 [[0,-1,0],[[0,0,0],[1,0,0],[1,0,1],[0,0,1]]],
 [[0,0,1],[[0,0,1],[1,0,1],[1,1,1],[0,1,1]]],
 [[0,0,-1],[[1,0,0],[0,0,0],[0,1,0],[1,1,0]]]
];
function makeModel(data){
 const [w,h,d]=data.size,raw=atob(data.blocks_b64),blocks=Uint8Array.from(raw,c=>c.charCodeAt(0));
 if(blocks.length!==w*h*d)throw Error('Volumen inválido');
 const at=(x,y,z)=>x<0||y<0||z<0||x>=w||y>=h||z>=d?0:blocks[(y*d+z)*w+x];
 const group=new THREE.Group();
 for(let z0=0;z0<d;z0+=16)for(let x0=0;x0<w;x0+=16){
  const batches=materials.map(()=>({positions:[],normals:[],colors:[],uvs:[],indices:[]}));
  for(let y=0;y<h;y++)for(let z=z0;z<Math.min(d,z0+16);z++)for(let x=x0;x<Math.min(w,x0+16);x++){
   const id=at(x,y,z);if(!id)continue;
   if(id>=shapes.length)throw Error('Material no disponible');
   const {positions,normals,colors,uvs,indices}=batches[id===23?1:id===24?2:0];
   for(const box of shapes[id])for(const [normal,corners] of faces){
    const axis=normal.findIndex(value=>value!==0),positive=normal[axis]>0;
    const boundary=box[axis+(positive?3:0)]===(positive?1:0);
    const adjacent=at(x+normal[0],y+normal[1],z+normal[2]);
    if(boundary && adjacent && ((adjacent!==23 && adjacent!==24 && shapes[adjacent]===cube) || ((id===23||id===24)&&id===adjacent)))continue;
    const tile=tileFor(id,normal),base=positions.length/3;
    for(const corner of corners){
     const local=corner.map((value,i)=>box[i+(value?3:0)]);
     positions.push(x+local[0],y+local[1],z+local[2]);normals.push(...normal);
     const u=axis===0?local[2]:local[0],v=axis===1?local[2]:local[1];
     uvs.push((tile%8+.02+.96*u)/8,1-(Math.floor(tile/8)+.98-.96*v)/6);
     let shade=1;
     for(let k=0;k<3;k++)if(k!==axis){
      const offset=[...normal];offset[k]=corner[k]?1:-1;
      if(at(x+offset[0],y+offset[1],z+offset[2]))shade-=.12;
     }
     colors.push(shade,shade,shade);
    }
    indices.push(base,base+1,base+2,base,base+2,base+3);
   }
  }
  batches.forEach(({positions,normals,colors,uvs,indices},i)=>{
   if(!positions.length)return;
   const g=new THREE.BufferGeometry();
   for(const [key,values,width] of [['position',positions,3],['normal',normals,3],['color',colors,3],['uv',uvs,2]])g.setAttribute(key,new THREE.Float32BufferAttribute(values,width));
   g.setIndex(indices);g.computeBoundingSphere();const mesh=new THREE.Mesh(g,materials[i]);mesh.castShadow=i===0;mesh.receiveShadow=true;group.add(mesh);
  });
 }
 return group;
}
function cameraView(kind='orbit'){
 if(!model||!lastView)return;
 const [w,h,d]=lastView.size,span=Math.max(w,d,h),center=new THREE.Vector3(w/2,h*.22,d/2);
 walking=kind==='walk';controls.enabled=!walking;controls.enablePan=!walking;dirty=true;
 controls.target.copy(center);
 sun.position.set(center.x-span*.65,h+span,center.z+span*.65);
 sun.target.position.copy(center);
 Object.assign(sun.shadow.camera,{left:-span,right:span,top:span,bottom:-span,far:span*4});
 sun.shadow.camera.updateProjectionMatrix();renderer.shadowMap.needsUpdate=true;
 if(kind==='walk'){const [x,y,z]=lastView.spawn||[w/2,1,d/2];camera.position.set(x+.5,y+1.62,z+.5);controls.target.set(x+.5,y+1.62,z+5);}
 else if(kind==='top')camera.position.set(w/2,span*1.65,d/2+.01);
 else if(kind==='front')camera.position.set(w/2,h*.5,d/2+span*1.65);
 else camera.position.set(w/2+span*.95,h*.35+span*.8,d/2+span*1.05);
 controls.update();
}
for(const id of ['orbit','top','front','walk','reset'])$(id).onclick=()=>{cameraView(id==='reset'?'orbit':id);for(const k of ['orbit','top','front','walk']){$(k).classList.toggle('active',k===(id==='reset'?'orbit':id));$(k).setAttribute('aria-pressed',String(k===(id==='reset'?'orbit':id)));}};
let lookPointer=null;
renderer.domElement.addEventListener('pointerdown',e=>{
 if(!walking)return;
 lookPointer={id:e.pointerId,x:e.clientX,y:e.clientY};renderer.domElement.setPointerCapture(e.pointerId);
});
renderer.domElement.addEventListener('pointermove',e=>{
 if(!walking||lookPointer?.id!==e.pointerId)return;
 const direction=camera.getWorldDirection(new THREE.Vector3()),angles=new THREE.Spherical().setFromVector3(direction);
 angles.theta-=(e.clientX-lookPointer.x)*.006;
 angles.phi=Math.max(.06,Math.min(Math.PI-.06,angles.phi+(e.clientY-lookPointer.y)*.006));
 lookPointer.x=e.clientX;lookPointer.y=e.clientY;
 controls.target.copy(camera.position).add(new THREE.Vector3().setFromSpherical(angles));
 camera.lookAt(controls.target);dirty=true;
});
for(const event of ['pointerup','pointercancel'])renderer.domElement.addEventListener(event,()=>{lookPointer=null;});
function walk(step,side=0){
 if(!walking)return;
 const forward=camera.getWorldDirection(new THREE.Vector3());forward.y=0;forward.normalize();
 const delta=forward.clone().multiplyScalar(step).add(new THREE.Vector3(-forward.z,0,forward.x).multiplyScalar(side));
 camera.position.add(delta);controls.target.add(delta);dirty=true;
}
window.addEventListener('keydown',e=>{
 if(!walking||['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;
 const moves={w:[1,0],s:[-1,0],a:[0,1],d:[0,-1],ArrowUp:[1,0],ArrowDown:[-1,0]};
 if(moves[e.key]){e.preventDefault();walk(...moves[e.key]);}
});
function spec(){return {layout:/\bhcf\b/i.test($('prompt').value)&&!/(sin|no|without)\s+hcf/i.test($('prompt').value)?'hcf':'general',size:Number($('size').value),height:Number($('height').value),theme:$('theme').value,seed:Number($('seed').value),...Object.fromEntries(flags.map(k=>[k,$(k).checked]))};}

function setStatus(message,error=false){status.textContent=message;status.parentElement.classList.toggle('error',error);}
function updateMode(){const auto=$('mode').value==='automatic';$('modeNote').textContent=auto?'Detallado: interpreta la descripción y diseña cada elemento.':'Rápido: aplica parámetros y reglas predefinidas.';$('modifyWrap').hidden=!(auto&&(lastView?.plan||lastView?.project_id));}
$('mode').onchange=updateMode;
function applyText(){
 const t=$('prompt').value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
 const m=t.match(/\b(\d{2,3})\s*[x×]\s*(\d{2,3})\b/);if(m){if(m[1]!==m[2])throw Error('Solo se admiten superficies cuadradas.');$('size').value=m[1];}
 const h=t.match(/altura\s*(?:de\s*)?(\d+)/);if(h)$('height').value=h[1];
 for(const [key,rx] of [['nordic',/nordic/],['medieval',/medieval/],['oriental',/oriental|japones/],['dark',/fantasia oscura|gotic/]])if(rx.test(t)){$('theme').value=key;break;}
 for(const [key,word] of [['castle','castillo'],['walls','murallas'],['roads','caminos|salidas'],['crates','crates'],['trees','arboles|vegetacion']]){const no=new RegExp('(?:sin|quita|elimina)\\s+(?:el |la |los |las )?(?:'+word+')\\b'),yes=new RegExp('\\b(?:'+word+')\\b');if(no.test(t)||yes.test(t))$(key).checked=!no.test(t);}
}
document.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>{$('prompt').value=b.dataset.example;try{applyText();}catch(e){setStatus(e.message,true);}});
$('random').onclick=()=>{$('seed').value=Math.floor(Math.random()*2147483648);};
async function api(url,payload){const r=await fetch(url,{...(payload===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Studio-Request':'1'},body:JSON.stringify(payload)}),cache:'no-store'});if(!r.ok){let msg='Solicitud fallida ('+r.status+')';try{const j=await r.json();if(typeof j.detail==='string')msg=j.detail;}catch{}throw Error(msg);}return r;}
let clock=null;
function start(){busy=true;$('stageLabel').textContent='Preparando diseño';download.disabled=true;$('generate').disabled=true;$('previewPlan').disabled=true;$('loading').hidden=false;$('generateText').textContent='Generando…';const then=Date.now();$('elapsed').textContent='0 s';clock=setInterval(()=>$('elapsed').textContent=Math.floor((Date.now()-then)/1000)+' s',1000);setStatus('Procesando el diseño…');}
function finish(){activeJob=null;$('cancelJob').hidden=true;busy=false;clearInterval(clock);$('loading').hidden=true;$('generate').disabled=false;$('previewPlan').disabled=false;download.disabled=!approved;$('generateText').textContent='Generar diseño';}
function display(data){mapInfo(data);$('zones').hidden=!Object.keys(data.zones||{}).length;if(data.project_id){localStorage.setItem('studioProject',data.project_id);refreshProjects(data.project_id).catch(e=>setStatus(e.message,true));}const next=makeModel(data);if(model){scene.remove(model);model.traverse(o=>{if(o.geometry)o.geometry.dispose();});}model=next;scene.add(model);approved=lastView=data;download.disabled=busy;$('empty').hidden=true;$('snapshot').disabled=false;$('projectTitle').textContent=data.plan?.title||'Diseño rápido';$('stats').textContent=data.size.join(' × ')+' · '+data.non_air.toLocaleString('es')+' bloques';$('revision').textContent=data.revision.slice(0,12);cameraView();updateMode();setStatus('Diseño listo. Explóralo o exporta la revisión actual.');}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitJob(id){activeJob=id;sessionStorage.setItem('studioJob',id);$('cancelJob').hidden=false;for(let n=0;n<390;n++){const job=await (await api('/api/studio/jobs/'+id)).json();$('stageLabel').textContent=job.stage||'Preparando diseño';if(job.state!=='working')sessionStorage.removeItem('studioJob');if(job.state==='ready')return job.result;if(job.state==='cancelled')throw Error('Generación cancelada.');if(job.state==='error')throw Error(job.error);await sleep(2000);}throw Error('El trabajo sigue en proceso o agotó el tiempo de espera.');}
form.onsubmit=async e=>{e.preventDefault();if(busy)return;try{applyText();if(!form.reportValidity())return;const s=spec(),description=$('prompt').value.trim(),auto=$('mode').value==='automatic';if(!description)throw Error('Escribe una descripción.');const editing=auto&&$('modify').checked&&lastView;const previous=editing?lastView?.plan:null;if(previous&&(previous.size!==s.size||previous.height!==s.height))throw Error('Para modificar conserva las dimensiones originales.');start();let data;if(auto){const job=await (await api('/api/studio/generate',{description,size:s.size,height:s.height,previous:previous||null,project_id:editing?lastView?.project_id:null,sequence:editing?lastView?.sequence:null})).json();data=await waitJob(job.id);}else{data=await (await api(privateProjects?'/api/studio/save-preview':'/api/build',privateProjects?{spec:s,description}:s)).json();}display(data);}catch(e){setStatus(e.message+(lastView?' · Se conserva el diseño anterior; no se generó uno nuevo.':''),true);}finally{finish();}};
$('previewPlan').onclick=async()=>{if(busy)return;try{const file=$('planFile').files[0];if(!file||file.size>180000)throw Error('Selecciona un plano válido de hasta 180 KB.');start();const plan=JSON.parse(await file.text());display(await (await api(privateProjects?'/api/studio/save-preview':'/api/architect/preview',privateProjects?{plan}:plan)).json());}catch(e){setStatus(e.message,true);}finally{finish();}};
function saveBlob(blob,name){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
download.onclick=async()=>{if(!approved||busy||!confirm('¿Exportar la revisión que estás viendo?'))return;const a=approved;download.disabled=true;busy=true;try{const r=a.project_id?await api('/api/studio/projects/'+a.project_id,{action:'export',name:a.revision}):await api(a.plan?'/api/architect/export':'/api/export',a.plan?{plan:a.plan,revision:a.revision}:{spec:a.spec,revision:a.revision});if(r.headers.get('X-Build-Revision')!==a.revision)throw Error('Revisión incorrecta');saveBlob(await r.blob(),'build-'+a.revision.slice(0,12)+'.schem');setStatus('Archivo exportado.');}catch(e){setStatus(e.message,true);}finally{busy=false;download.disabled=!approved;}};
$('zoomIn').onclick=()=>{if(walking){walk(1);return;}camera.position.sub(controls.target).multiplyScalar(.8).add(controls.target);controls.update();};
$('zoomOut').onclick=()=>{if(walking){walk(-1);return;}camera.position.sub(controls.target).multiplyScalar(1.25).add(controls.target);controls.update();};
$('fullscreen').onclick=()=>{const v=$('viewport');if(document.fullscreenElement){document.exitFullscreen();return;}if(v.classList.contains('expanded')){v.classList.remove('expanded');return;}if(v.requestFullscreen)v.requestFullscreen().catch(()=>v.classList.add('expanded'));else v.classList.add('expanded');};
$('snapshot').onclick=()=>{if(!lastView)return;renderer.render(scene,camera);renderer.domElement.toBlob(b=>{if(b)saveBlob(b,'build-'+lastView.revision.slice(0,12)+'.png');},'image/png');};
function mapInfo(data){
 const labels={crates:'Crates',npcs:'NPCs',shop:'Tienda',repair:'Reparación',enchant:'Encantamientos',potions:'Pociones'};
 const options=[];
 if(data.spawn)options.push(new Option('Punto de aparición',data.spawn.join(',')));
 for(const [kind,points] of Object.entries(data.zones||{})){
  points.forEach((point,i)=>options.push(new Option((labels[kind]||kind)+' · '+(i+1),point.join(','))));
 }
 $('landmarks').replaceChildren(...options);$('mapInfo').hidden=!options.length;
 $('qualityNote').textContent=data.quality?'Huella construida '+data.quality.footprint_percent+' % · '+data.quality.isolated_blocks+' bloques aislados.':'';
}
$('focusLandmark').onclick=()=>{
 const point=$('landmarks').value;if(!point||!model)return;
 walking=false;controls.enabled=true;controls.enablePan=true;
 const [x,y,z]=point.split(',').map(Number);
 controls.target.set(x+.5,y+.5,z+.5);camera.position.set(x+5,y+4,z-7);controls.update();dirty=true;
};
async function refreshProjects(selected){
 const rows=await (await api('/api/studio/projects')).json();
 $('projects').replaceChildren(...rows.map(row=>new Option(row.name,row.id)));
 if(selected&&rows.some(row=>row.id===selected))$('projects').value=selected;
 const row=rows.find(item=>item.id===lastView?.project_id);
 if(row)$('projectTitle').textContent=row.name;
 return rows;
}
function restore(data){
 $('prompt').value=data.description||'';$('size').value=data.size[0];$('height').value=data.size[1];
 if(data.spec){for(const key of [...flags,'theme','seed']){if(flags.includes(key))$(key).checked=data.spec[key];else $(key).value=data.spec[key];}}
 display(data);
}
async function projectAction(action){
 if(busy)return;
 const id=$('projects').value;if(!id)return;
 let name='';
 if(action==='rename'){name=prompt('Nombre del proyecto',$('projects').selectedOptions[0].text)?.trim();if(!name)return;}
 if(action==='delete'&&!confirm('¿Eliminar el proyecto y todas sus revisiones?'))return;
 if(action==='history'){
  const result=await (await api('/api/studio/projects/'+id,{action})).json();
  name=prompt('Revisiones guardadas: '+result.revisions.join(', '),String(lastView?.sequence||result.revisions[0]));if(!name)return;action='restore';
 }
 const result=await (await api('/api/studio/projects/'+id,{action,name})).json();
 if(action==='delete'){
  if(lastView?.project_id===id){localStorage.removeItem('studioProject');location.reload();return;}
  await refreshProjects(lastView?.project_id);return;
 }
 restore(result);
}
for(const [id,action] of Object.entries({openProject:'open',rename:'rename',delete:'delete',duplicate:'duplicate',undo:'undo',redo:'redo',history:'history'})){
 $(id).onclick=()=>projectAction(action).catch(e=>setStatus(e.message,true));
}
$('zones').onclick=()=>saveBlob(new Blob([JSON.stringify({revision:lastView.revision,origin:[0,0,0],spawn:lastView.spawn,exits:lastView.exits,zones:lastView.zones},null,2)],{type:'application/json'}),'coordenadas-'+lastView.revision.slice(0,12)+'.json');
$('cancelJob').onclick=()=>{if(activeJob)api('/api/studio/jobs/'+activeJob+'/cancel',{}).catch(e=>setStatus(e.message,true));};
api('/api/health').then(r=>r.json()).then(async d=>{$('connection').textContent='En línea';$('connection').parentElement.classList.add('ready');if(d.automatic){const o=$('mode').options[1];o.disabled=false;o.textContent='Detallado';$('mode').value='automatic';}updateMode();privateProjects=!!d.projects;$('projectsPanel').hidden=!privateProjects;
 if(privateProjects){
  const id=localStorage.getItem('studioProject'),rows=await refreshProjects(id);
  if(id&&rows.some(row=>row.id===id))await projectAction('open');
  const job=sessionStorage.getItem('studioJob');
  if(job){start();try{display(await waitJob(job));}catch(e){sessionStorage.removeItem('studioJob');setStatus(e.message,true);}finally{finish();}}
 }
}).catch(()=>{$('connection').textContent='Sin conexión';});
