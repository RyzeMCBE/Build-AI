import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const view=document.getElementById('view'), status=document.getElementById('status'), button=document.getElementById('download');
try {
 const response=await fetch('/api/demo'); if(!response.ok) throw Error('No se pudo cargar la escena');
 const data=await response.json(), [w,h,d]=data.size;
 const scene=new THREE.Scene(); scene.background=new THREE.Color(0x9cc8e7);
 const camera=new THREE.PerspectiveCamera(50,1,.1,500);
 camera.position.set(w*1.3,h*2.6,d*1.5);
 const renderer=new THREE.WebGLRenderer({antialias:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2)); view.append(renderer.domElement);
 const controls=new OrbitControls(camera,renderer.domElement); controls.target.set(w/2,h/3,d/2);
 controls.enableDamping=true; controls.minDistance=2; controls.maxDistance=180; controls.update();
 scene.add(new THREE.HemisphereLight(0xffffff,0x67715d,2));
 const light=new THREE.DirectionalLight(0xffffff,2); light.position.set(-20,40,30); scene.add(light);
 const colors=[0,0x8a8d91,0x62696c,0x795331,0x639a43,0xd6af36];
 const geo=new THREE.BoxGeometry(1,1,1), matrix=new THREE.Matrix4();
 const at=(x,y,z)=>x<0||x>=w||y<0||y>=h||z<0||z>=d?0:data.blocks[(y*d+z)*w+x];
 const visible=(x,y,z)=>[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]].some(([a,b,c])=>!at(x+a,y+b,z+c));
 for(let id=1;id<data.palette.length;id++){
  const positions=[];
  for(let y=0;y<h;y++)for(let z=0;z<d;z++)for(let x=0;x<w;x++)if(at(x,y,z)===id&&visible(x,y,z))positions.push([x+.5,y+.5,z+.5]);
  const mesh=new THREE.InstancedMesh(geo,new THREE.MeshLambertMaterial({color:colors[id]}),positions.length);
  positions.forEach(([x,y,z],i)=>mesh.setMatrixAt(i,matrix.makeTranslation(x,y,z)));
  mesh.instanceMatrix.needsUpdate=true; scene.add(mesh);
 }
 const resize=()=>{const W=view.clientWidth,H=view.clientHeight;if(!W||!H)return;renderer.setSize(W,H);camera.aspect=W/H;camera.updateProjectionMatrix();};
 new ResizeObserver(resize).observe(view);resize();
 renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera);});
 status.textContent=data.size.join(' × ')+' · '+data.non_air+' bloques sólidos';
 button.disabled=false;
 button.onclick=async()=>{if(!confirm('¿Exportar esta escena de prueba?'))return;button.disabled=true;try{const r=await fetch('/api/demo/export',{method:'POST'});if(!r.ok)throw Error('Error al exportar');const url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download='build-ai-demo.schem';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){status.textContent=e.message;}finally{button.disabled=false;}};
} catch(e) {status.textContent='Error: '+e.message;}
