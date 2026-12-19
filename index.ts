import { createClient } from 'npm:@supabase/supabase-js@2.49.4';
const cors={'Access-Control-Allow-Origin':'https://tamtungtien95-a11y.github.io','Access-Control-Allow-Headers':'authorization, x-client-info, apikey, content-type','Access-Control-Allow-Methods':'POST, OPTIONS'};
const reply=(body:unknown,status=200)=>new Response(JSON.stringify(body),{status,headers:{...cors,'Content-Type':'application/json'}});
Deno.serve(async req=>{
 if(req.method==='OPTIONS')return new Response(null,{headers:cors});
 if(req.method!=='POST')return reply({error:'Method'},405);
 try{
 const url=Deno.env.get('SUPABASE_URL')!, anon=Deno.env.get('SUPABASE_ANON_KEY')!, service=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
 const auth=req.headers.get('Authorization')||'';
 const user=createClient(url,anon,{global:{headers:{Authorization:auth}},auth:{persistSession:false}});
 const {data:{user:identity},error:authError}=await user.auth.getUser();
 if(authError||!identity)return reply({error:'Unauthorized'},401);
 const role=await user.rpc('mm70_effective_role'), pw=await user.rpc('mm72_password_pending');
 if(role.error||role.data!=='admin'||pw.error||pw.data!==false)return reply({error:'ADM required'},403);
 const db=createClient(url,service,{auth:{persistSession:false}}), body=await req.json();
 if(body.action==='history'){const r=await db.from('ist_report_log').select('report_date,kind,slot,status,created_at').order('created_at',{ascending:false}).limit(30);if(r.error)throw Error('History unavailable');return reply(r.data);}
 if(body.action!=='send'||!['attendance','ot'].includes(body.kind)||!/^\d{4}-\d{2}-\d{2}$/.test(body.date)||typeof body.image!=='string'||!body.image.startsWith('data:image/png;base64,')||body.image.length>14000000)return reply({error:'Invalid report'},400);
 const token=Deno.env.get('IST_BOT_TOKEN'),chat=Deno.env.get('IST_GROUP_ID');if(!token||!chat)return reply({error:'Bot chưa cấu hình'},503);
 const slot=body.slot||null;if(slot&&!['0930','2130','1700','0500'].includes(slot))return reply({error:'Invalid slot'},400);
 const bytes=Uint8Array.from(atob(body.image.split(',')[1]),c=>c.charCodeAt(0));if(bytes.length>10000000||bytes[0]!==137||bytes[1]!==80)return reply({error:'Invalid PNG'},400);
 const r=await db.from('ist_report_log').insert({report_date:body.date,kind:body.kind,slot,status:'sending'}).select('id').single();
 if(r.error){if(r.error.code==='23505')return reply({skipped:true,reason:'Already claimed'});throw Error('Log unavailable');}
 const form=new FormData();form.set('chat_id',chat);form.set('caption',`Dear A @ Phạm Thang\n\nE gửi báo cáo nhân lực ${body.kind==='ot'?'OT  ':''}MM ca C đi làm ngày ${body.date.split('-').reverse().join('/')}\n\nE xin cảm ơn !`);form.set('photo',new Blob([bytes],{type:'image/png'}),'report.png');
 let ok=false;try{const res=await fetch(`https://bot-api.zaloplatforms.com/bot${token}/sendPhoto`,{method:'POST',body:form});ok=res.ok&&(await res.json()).ok===true;}catch{/* uncertain delivery; do not retry automatically */}
 await db.from('ist_report_log').update({status:ok?'sent':'check_required'}).eq('id',r.data.id);
 return reply({ok,status:ok?'sent':'check_required'},ok?200:502);
 }catch{return reply({error:'IST report failed'},500);}
});
