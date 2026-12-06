import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
const flags=['castle','walls','roads','crates','trees'];
const status=$('status'), view=$('view'), download=$('download'), form=$('config');
let approved=null,busy=false,model=null,lastView=null;
const scene=new THREE.Scene();scene.background=new THREE.Color(0x93b2c7);
const camera=new THREE.PerspectiveCamera(50,1,.1,1200);
camera.position.set(160,100,160);
const renderer=new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));view.append(renderer.domElement);
const controls=new OrbitControls(camera,renderer.domElement);
controls.enableDamping=true;controls.minDistance=1;controls.maxDistance=650;
scene.add(new THREE.HemisphereLight(0xffffff,0x78806c,1.8));
const sun=new THREE.DirectionalLight(0xffffff,1.8);sun.position.set(-80,150,100);scene.add(sun);
const resize=()=>{const w=view.clientWidth,h=view.clientHeight;if(!w||!h)return;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();};
new ResizeObserver(resize).observe(view);resize();
renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera);});
const bases=['#000000','#888b90','#777b80','#92724e','#679c43','#e3b82b','#553c2c','#b79a65','#a2a2a0','#42464f','#863c58','#e3dfd6','#a84e40','#75603d','#54813d','#e4a951','#849077','#828282','#94979a'];
// Original pixel patterns, not Mojang assets. UV inset prevents atlas bleeding.
function atlas(){
 const cols=8,rows=3,tile=16,canvas=document.createElement('canvas');canvas.width=cols*tile;canvas.height=rows*tile;
 const ctx=canvas.getContext('2d');
 for(let id=0;id<bases.length;id++){
  const ox=id%cols*tile,oy=Math.floor(id/cols)*tile;ctx.fillStyle=bases[id];ctx.fillRect(ox,oy,tile,tile);
  for(let y=0;y<tile;y++)for(let x=0;x<tile;x++){const v=((x*37+y*73+id*101)^(x*y*13))%9;ctx.fillStyle=v<4?'rgba(0,0,0,.12)':'rgba(255,255,255,.09)';ctx.fillRect(ox+x,oy+y,1,1);}
  if([1,9,16,18].includes(id)){ctx.fillStyle='rgba(0,0,0,.28)';for(let y=0;y<16;y+=5){ctx.fillRect(ox,oy+y,16,1);for(let x=(y%2)*5;x<16;x+=8)ctx.fillRect(ox+x,oy+y,1,5);}}
  if([3,6,7,10].includes(id)){ctx.fillStyle='rgba(0,0,0,.23)';for(let y=0;y<16;y+=4){ctx.fillRect(ox,oy+y,16,1);ctx.fillRect(ox+(y%8?8:2),oy+y,1,4);}}
 }
 const tex=new THREE.CanvasTexture(canvas);tex.magFilter=THREE.NearestFilter;tex.minFilter=THREE.NearestFilter;tex.generateMipmaps=false;tex.colorSpace=THREE.SRGBColorSpace;return tex;
}
const texture=atlas(),material=new THREE.MeshLambertMaterial({map:texture});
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
  const positions=[],normals=[],uvs=[],indices=[];
  for(let y=0;y<h;y++)for(let z=z0;z<Math.min(d,z0+16);z++)for(let x=x0;x<Math.min(w,x0+16);x++){
   const id=at(x,y,z);if(!id)continue;
   if(id>=bases.length)throw Error('Material no disponible');
   const u0=(id%8+.02)/8,u1=(id%8+.98)/8,v0=1-(Math.floor(id/8)+.98)/3,v1=1-(Math.floor(id/8)+.02)/3;
   for(const [normal,corners] of faces){if(at(x+normal[0],y+normal[1],z+normal[2]))continue;
    const base=positions.length/3;
    for(const [a,b,c] of corners){positions.push(x+a,y+b,z+c);normals.push(...normal);}
    uvs.push(u0,v0,u1,v0,u1,v1,u0,v1);indices.push(base,base+1,base+2,base,base+2,base+3);
   }
  }
  if(!positions.length)continue;
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2));g.setIndex(indices);g.computeBoundingSphere();group.add(new THREE.Mesh(g,material));
 }
 return group;
}
function cameraView(kind='orbit'){
 if(!model||!lastView)return;
 const [w,h,d]=lastView.size,span=Math.max(w,d,h),center=new THREE.Vector3(w/2,h*.22,d/2);
 controls.target.copy(center);
 if(kind==='top')camera.position.set(w/2,span*1.65,d/2+.01);
 else if(kind==='front')camera.position.set(w/2,h*.5,d/2+span*1.65);
 else camera.position.set(w/2+span*.95,h*.35+span*.8,d/2+span*1.05);
 controls.update();
}
for(const id of ['orbit','top','front','reset'])$(id).onclick=()=>{cameraView(id==='reset'?'orbit':id);for(const k of ['orbit','top','front']){$(k).classList.toggle('active',k===(id==='reset'?'orbit':id));$(k).setAttribute('aria-pressed',String(k===(id==='reset'?'orbit':id)));}};
function spec(){return {size:Number($('size').value),height:Number($('height').value),theme:$('theme').value,seed:Number($('seed').value),...Object.fromEntries(flags.map(k=>[k,$(k).checked]))};}

function setStatus(message,error=false){status.textContent=message;status.parentElement.classList.toggle('error',error);}
function updateMode(){const auto=$('mode').value==='automatic';$('modeNote').textContent=auto?'Detallado: interpreta la descripción y diseña cada elemento.':'Rápido: aplica parámetros y reglas predefinidas.';$('modifyWrap').hidden=!(auto&&lastView?.plan);}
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
function start(){busy=true;download.disabled=true;$('generate').disabled=true;$('previewPlan').disabled=true;$('loading').hidden=false;$('generateText').textContent='Generando…';const then=Date.now();$('elapsed').textContent='0 s';clock=setInterval(()=>$('elapsed').textContent=Math.floor((Date.now()-then)/1000)+' s',1000);setStatus('Procesando el diseño…');}
function finish(){busy=false;clearInterval(clock);$('loading').hidden=true;$('generate').disabled=false;$('previewPlan').disabled=false;download.disabled=!approved;$('generateText').textContent='Generar diseño';}
function display(data){const next=makeModel(data);if(model){scene.remove(model);model.traverse(o=>{if(o.geometry)o.geometry.dispose();});}model=next;scene.add(model);approved=lastView=data;$('empty').hidden=true;$('snapshot').disabled=false;$('projectTitle').textContent=data.plan?.title||'Diseño rápido';$('stats').textContent=data.size.join(' × ')+' · '+data.non_air.toLocaleString('es')+' bloques';$('revision').textContent=data.revision.slice(0,12);cameraView();updateMode();setStatus('Diseño listo. Explóralo o exporta la revisión actual.');}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitJob(id){for(let n=0;n<180;n++){const job=await (await api('/api/studio/jobs/'+id)).json();if(job.state==='ready')return job.result;if(job.state==='error')throw Error(job.error);await sleep(2000);}throw Error('El trabajo sigue en proceso o agotó el tiempo de espera.');}
form.onsubmit=async e=>{e.preventDefault();if(busy)return;try{applyText();if(!form.reportValidity())return;const s=spec(),description=$('prompt').value.trim(),auto=$('mode').value==='automatic';if(!description)throw Error('Escribe una descripción.');const previous=$('modify').checked?lastView?.plan:null;if(previous&&(previous.size!==s.size||previous.height!==s.height))throw Error('Para modificar conserva las dimensiones originales.');start();let data;if(auto){const job=await (await api('/api/studio/generate',{description,size:s.size,height:s.height,previous:previous||null})).json();data=await waitJob(job.id);}else{data=await (await api('/api/build',s)).json();}display(data);}catch(e){setStatus(e.message,true);}finally{finish();}};
$('previewPlan').onclick=async()=>{if(busy)return;try{const file=$('planFile').files[0];if(!file||file.size>180000)throw Error('Selecciona un plano válido de hasta 180 KB.');start();display(await (await api('/api/architect/preview',JSON.parse(await file.text()))).json());}catch(e){setStatus(e.message,true);}finally{finish();}};
function saveBlob(blob,name){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
download.onclick=async()=>{if(!approved||busy||!confirm('¿Exportar la revisión que estás viendo?'))return;const a=approved;download.disabled=true;busy=true;try{const r=await api(a.plan?'/api/architect/export':'/api/export',a.plan?{plan:a.plan,revision:a.revision}:{spec:a.spec,revision:a.revision});if(r.headers.get('X-Build-Revision')!==a.revision)throw Error('Revisión incorrecta');saveBlob(await r.blob(),'build-'+a.revision.slice(0,12)+'.schem');setStatus('Archivo exportado.');}catch(e){setStatus(e.message,true);}finally{busy=false;download.disabled=!approved;}};
$('zoomIn').onclick=()=>{camera.position.sub(controls.target).multiplyScalar(.8).add(controls.target);controls.update();};
$('zoomOut').onclick=()=>{camera.position.sub(controls.target).multiplyScalar(1.25).add(controls.target);controls.update();};
$('fullscreen').onclick=()=>{const v=$('viewport');if(document.fullscreenElement){document.exitFullscreen();return;}if(v.classList.contains('expanded')){v.classList.remove('expanded');return;}if(v.requestFullscreen)v.requestFullscreen().catch(()=>v.classList.add('expanded'));else v.classList.add('expanded');};
$('snapshot').onclick=()=>{if(!lastView)return;renderer.render(scene,camera);renderer.domElement.toBlob(b=>{if(b)saveBlob(b,'build-'+lastView.revision.slice(0,12)+'.png');},'image/png');};
api('/api/health').then(r=>r.json()).then(d=>{$('connection').textContent='En línea';$('connection').parentElement.classList.add('ready');if(d.automatic&&location.protocol==='https:'){const o=$('mode').options[1];o.disabled=false;o.textContent='Detallado';$('mode').value='automatic';}updateMode();}).catch(()=>{$('connection').textContent='Sin conexión';});
