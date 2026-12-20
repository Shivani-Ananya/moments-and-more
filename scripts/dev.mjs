/**
 * Start the full development stack with one command.
 * Reuse a healthy Moments & More backend, or start a local Python backend
 * and wait until the real auth API responds before launching Vite.
 */
import {spawn, spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {existsSync} from 'node:fs';
import http from 'node:http';

const root=fileURLToPath(new URL('../',import.meta.url));
const port=Number(process.env.MOMENTS_API_PORT || 8000);
if(!Number.isInteger(port)||port<1024||port>65535){
 console.error('MOMENTS_API_PORT must be a port between 1024 and 65535.');
 process.exit(1);
}
const vite=resolve(root,'node_modules/vite/bin/vite.js');
if(!existsSync(vite)){console.error('Vite is missing. Run npm install first.');process.exit(1);}
const children=[];
let stopping=false;
let backendExited=false;
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));

function jsonGet(path){
 return new Promise(resolve=>{
  const req=http.get({hostname:'127.0.0.1',port,path,timeout:1000},res=>{
   let body='';
   res.on('data',chunk=>{body+=chunk;if(body.length>10000)req.destroy()});
   res.on('end',()=>{try{resolve({status:res.statusCode,data:JSON.parse(body)})}catch{resolve(null)}});
   res.on('error',()=>resolve(null));
  });
  req.on('timeout',()=>req.destroy());
  req.on('error',()=>resolve(null));
 });
}
async function healthy(){
 const health=await jsonGet('/api/health');
 if(health?.status!==200||health.data?.status!=='ok')return false;
 const auth=await jsonGet('/api/auth/me');
 return auth?.status===200&&auth.data&&Object.hasOwn(auth.data,'user');
}
function findPython(){
 const candidates=process.platform==='win32'?[['py',['-3']],['python',[]],['python3',[]]]:[['python3',[]],['python',[]]];
 for(const [cmd,args] of candidates){
  const result=spawnSync(cmd,[...args,'-c','import sys; print(sys.version_info >= (3,10))'],{encoding:'utf-8',windowsHide:true,timeout:5000});
  if(result.status===0&&result.stdout.trim()==='True')return {cmd,args};
 }
 return null;
}
function stop(code=0){
 if(stopping)return;
 stopping=true;
 for(const child of children.reverse()){
  if(child.exitCode!==null||!child.pid)continue;
  if(process.platform==='win32'){
   // Kill only processes started by this launcher, never a reused backend.
   spawnSync('taskkill',['/pid',String(child.pid),'/T','/F'],{stdio:'ignore',windowsHide:true});
  }else child.kill('SIGTERM');
 }
 process.exit(code);
}
process.on('SIGINT',()=>stop(0));
process.on('SIGTERM',()=>stop(0));

try{
 if(await healthy()){
  console.log(`[Moments & More] Reusing the running API on http://127.0.0.1:${port}`);
 }else{
  const python=findPython();
  if(!python)throw Error('Python 3.10+ could not be found. Install Python, then rerun npm run dev.');
  console.log(`[Moments & More] Starting Python API on port ${port}…`);
  const backend=spawn(python.cmd,[...python.args,'backend/server.py'],{
   cwd:root,stdio:'inherit',windowsHide:true,
   env:{...process.env,PORT:String(port),MOMENTS_HOST:'127.0.0.1',MOMENTS_HTTPS:'0'}
  });
  children.push(backend);
  backend.on('error',()=>{backendExited=true});
  backend.on('exit',()=>{backendExited=true;if(!stopping&&children.length>1){console.error('[Moments & More] API stopped. Restart npm run dev.');stop(1)}});
  let ready=false;
  for(let retry=0;retry<70&&!backendExited;retry++){
   if(await healthy()){ready=true;break}
   await sleep(150);
  }
  if(!ready||backendExited)throw Error(`API could not start on port ${port}. Check the Python error above, or close the application already using that port.`);
 }
 console.log('[Moments & More] Auth API ready. Starting Vite…');
 const frontend=spawn(process.execPath,[vite,...process.argv.slice(2)],{
  cwd:root,stdio:'inherit',windowsHide:true,env:{...process.env,MOMENTS_API_PORT:String(port)}
 });
 children.push(frontend);
 frontend.on('error',error=>{console.error(error.message);stop(1)});
 frontend.on('exit',code=>stop(code??0));
}catch(error){
 console.error('[Moments & More] '+error.message);stop(1);
}
