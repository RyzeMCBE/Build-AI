import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
const flags=['castle','walls','roads','crates','trees'];
const status=$('status'), view=$('view'), download=$('download'), form=$('config');
let approved=null,busy=false,model=null;
const scene=new THREE.Scene();scene.background=new THREE.Color(0x9cc8e7);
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
 if(!approved)return;
 const [w,h,d]=approved.size,span=Math.max(w,d,h),center=new THREE.Vector3(w/2,h*.22,d/2);
 controls.target.copy(center);
 if(kind==='top')camera.position.set(w/2,span*1.65,d/2+.01);
 else if(kind==='front')camera.position.set(w/2,h*.5,d/2+span*1.65);
 else camera.position.set(w/2+span*.95,h*.35+span*.8,d/2+span*1.05);
 controls.update();
}
for(const id of ['orbit','top','front','reset'])$(id).onclick=()=>cameraView(id==='reset'?'orbit':id);
function spec(){return {size:Number($('size').value),height:Number($('height').value),theme:$('theme').value,seed:Number($('seed').value),...Object.fromEntries(flags.map(k=>[k,$(k).checked]))};}
function dirty(){approved=null;download.disabled=true;status.textContent='Configuración modificada. Genera una nueva vista previa.';}
form.addEventListener('input',dirty);
$('random').onclick=()=>{$('seed').value=Math.floor(Math.random()*2147483648);dirty();};
$('parse').onclick=()=>{
 const t=$('prompt').value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');const found=[];
 const size=t.match(/\b(\d{2,3})\s*[x×]\s*(\d{2,3})\b/);
 if(size){if(size[1]!==size[2]||+size[1]<64||+size[1]>200){$('parseNote').textContent='Solo se admiten tamaños cuadrados de 64 a 200.';return;} $('size').value=size[1];found.push('tamaño');}
 for(const [key,pattern] of [['height',/altura\s*(?:de\s*)?(\d+)/],['seed',/semilla\s*(\d+)/]]){const m=t.match(pattern);if(m){$(key).value=m[1];found.push(key==='height'?'altura':'semilla');}}
 for(const [key,pattern] of [['nordic',/nordic[oa]/],['medieval',/medieval/],['oriental',/oriental|japones/],['dark',/fantasia oscura|gotic[oa]/]])if(pattern.test(t)){$('theme').value=key;found.push('estilo');break;}
 for(const [key,word] of [['castle','castillo'],['walls','murallas'],['roads','caminos|salidas'],['crates','crates'],['trees','arboles|vegetacion']]){
  const no=new RegExp('(?:sin|quita|elimina)\\s+(?:el |la |los |las )?(?:'+word+')\\b');
  const yes=new RegExp('\\b(?:'+word+')\\b');
  if(no.test(t)||yes.test(t)){$(key).checked=!no.test(t);found.push(key);}
 }
 $('parseNote').textContent=found.length?'Aplicado: '+found.join(', ')+'. Revisa los controles; otras instrucciones no se interpretan.':'No se reconocieron parámetros. Usa los controles.';
 if(found.length)dirty();
};
async function post(url,payload,extra={}){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json',...extra},body:JSON.stringify(payload)});if(!r.ok){let message='Solicitud fallida ('+r.status+')';try{const j=await r.json();if(typeof j.detail==='string')message=j.detail;else if(Array.isArray(j.detail))message=j.detail.map(x=>x.loc.join('.')+': '+x.msg).join('; ');}catch{}throw Error(message);}return r;}
form.onsubmit=async e=>{
 e.preventDefault();if(busy)return;busy=true;dirty();const requested=spec();
 $('generate').disabled=true;status.textContent='Generando bloques y malla…';
 try{
  const data=await (await post('/api/build',requested)).json();
  if(JSON.stringify(spec())!==JSON.stringify(requested)){status.textContent='La configuración cambió; genera otra vista.';return;}
  const next=makeModel(data);
  if(model){scene.remove(model);model.traverse(o=>{if(o.geometry)o.geometry.dispose();});}
  model=next;scene.add(model);approved=data;cameraView();download.disabled=false;
  $('stats').textContent=data.size.join(' × ')+' · '+data.non_air.toLocaleString('es')+' bloques · revisión '+data.revision.slice(0,12);
  status.textContent='Vista lista. Revisa el diseño y confirma para exportar.';
 }catch(e){status.textContent=e.message;}finally{busy=false;$('generate').disabled=false;}
};
download.onclick=async()=>{
 if(!approved||busy||!confirm('¿Exportar exactamente la revisión mostrada?'))return;
 const chosen=approved;busy=true;download.disabled=true;
 try{const r=await post(chosen.plan?'/api/architect/export':'/api/export',chosen.plan?{plan:chosen.plan,revision:chosen.revision}:{spec:chosen.spec,revision:chosen.revision});if(r.headers.get('X-Build-Revision')!==chosen.revision)throw Error('Revisión incorrecta');
 const url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download='build-ai-'+chosen.revision.slice(0,12)+'.schem';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent='Exportación preparada.';
 }catch(e){status.textContent=e.message;}finally{busy=false;download.disabled=!approved;}
};

let previousPlan=null;
function architectRequest(){
 if(!form.reportValidity())throw Error('Revisa las dimensiones del formulario');
 const description=$('prompt').value.trim();
 if(!description)throw Error('Escribe qué deseas construir o modificar');
 const {size,height}=spec();
 return {description,size,height,previous:previousPlan&&previousPlan.size===size&&previousPlan.height===height?previousPlan:null};
}
$('architectPrompt').onclick=async()=>{
 if(busy)return;
 try{
  const data=await (await post('/api/architect/prompt',architectRequest())).json();
  $('architectText').value=data.prompt;$('architectText').hidden=false;$('copyArchitect').hidden=false;
  status.textContent='Copia las instrucciones en ChatGPT y pega su plano JSON.';
 }catch(e){status.textContent=e.message;}
};
$('copyArchitect').onclick=async()=>{
 const el=$('architectText');
 try{if(navigator.clipboard){await navigator.clipboard.writeText(el.value);status.textContent='Instrucciones copiadas.';return;}}catch{}
 el.focus();el.select();el.setSelectionRange(0,el.value.length);
 if(document.execCommand('copy'))status.textContent='Instrucciones copiadas.';
 else status.textContent='Mantén pulsado el texto y selecciona Copiar.';
};
$('planJson').addEventListener('input',dirty);
async function showArchitect(url,payload,headers={}){
 if(busy)return;
 busy=true;dirty();$('generate').disabled=true;$('previewPlan').disabled=true;$('autoBuild').disabled=true;
 status.textContent='Preparando geometría y bloques del plano…';
 const original=$('planJson').value, originalSpec=JSON.stringify(spec());
 try{
  const data=await (await post(url,payload,headers)).json();
  if(original!==$('planJson').value||originalSpec!==JSON.stringify(spec()))throw Error('La configuración cambió durante la generación. Vuelve a generar.');
  const next=makeModel(data);
  if(model){scene.remove(model);model.traverse(o=>{if(o.geometry)o.geometry.dispose();});}
  model=next;scene.add(model);approved=data;previousPlan=data.plan;
  $('planJson').value=JSON.stringify(data.plan,null,2);
  $('size').value=data.plan.size;$('height').value=data.plan.height;
  cameraView();download.disabled=false;
  $('stats').textContent=data.plan.title+' · '+data.size.join(' × ')+' · '+data.non_air.toLocaleString('es')+' bloques · '+data.revision.slice(0,12);
  status.textContent='Plano validado. Revisa y confirma para exportar.';
 }catch(e){status.textContent=e.message;}finally{busy=false;$('generate').disabled=false;$('previewPlan').disabled=false;$('autoBuild').disabled=false;}
}
$('previewPlan').onclick=()=>{
 try{
  let raw=$('planJson').value.trim().replace(/^```(?:json)?\s*/i,'').replace(/\s*```$/,'');
  showArchitect('/api/architect/preview',JSON.parse(raw));
 }catch(e){status.textContent='JSON inválido: '+e.message;}
};
fetch('/api/health').then(r=>r.json()).then(d=>{if(d.automatic&&location.protocol==='https:')$('autoPanel').hidden=false;}).catch(()=>{});
$('autoBuild').onclick=()=>{
 if(busy)return;
 try{
  if(location.protocol!=='https:')throw Error('Se requiere HTTPS');
  const request=architectRequest(),token=$('adminToken').value;
  if(!token)throw Error('Escribe el token de administrador');
  if(!confirm('Esta solicitud utiliza la API de pago de OpenAI. ¿Continuar?'))return;
  showArchitect('/api/architect/automatic',request,{'X-Build-AI-Token':token});
 }catch(e){status.textContent=e.message;}
};
