const fileInput=document.getElementById('files'), uploadBtn=document.getElementById('uploadBtn');
const statusEl=document.getElementById('status'), workspace=document.getElementById('workspace');
let docs=[], selected=0;
fileInput.addEventListener('change',()=>{uploadBtn.disabled=!fileInput.files.length;statusEl.textContent=`已选择 ${fileInput.files.length} 个文件`;});
const dz=document.getElementById('dropzone');
dz.addEventListener('dragover',e=>{e.preventDefault();dz.classList.add('drag')});
dz.addEventListener('dragleave',()=>dz.classList.remove('drag'));
dz.addEventListener('drop',e=>{e.preventDefault();dz.classList.remove('drag');fileInput.files=e.dataTransfer.files;uploadBtn.disabled=!fileInput.files.length;statusEl.textContent=`已选择 ${fileInput.files.length} 个文件`;});
uploadBtn.addEventListener('click',async()=>{
 const fd=new FormData(); [...fileInput.files].forEach(f=>fd.append('files',f));
 uploadBtn.disabled=true;statusEl.textContent='正在解析文件…';
 try{const r=await fetch('/api/upload',{method:'POST',body:fd});if(!r.ok)throw new Error(await r.text());
 docs=(await r.json()).documents;selected=0;workspace.classList.remove('hidden');renderList();renderDoc();statusEl.textContent=`处理完成：${docs.length} 个文件`;
 }catch(e){statusEl.textContent='处理失败：'+e.message;}finally{uploadBtn.disabled=false;}
});
function currentPage(){return docs[selected]?.pages?.[0]||null}
function renderList(){document.getElementById('docItems').innerHTML='';docs.forEach((d,i)=>{const b=document.createElement('button');b.className='docitem'+(i===selected?' active':'');b.textContent=d.filename;b.onclick=()=>{selected=i;renderList();renderDoc()};document.getElementById('docItems').appendChild(b);});}
function renderDoc(){
 const d=docs[selected], page=currentPage();document.getElementById('docTitle').textContent=d.filename;
 document.getElementById('pageInfo').textContent=page?`第 ${page.page} 页 · ${page.width} × ${page.height} · ${page.elements.length} 个对象`:'没有可用页面';
 const w=document.getElementById('warnings');w.innerHTML='';(d.warnings||[]).forEach(x=>{const p=document.createElement('div');p.className='warnings';p.textContent=x;w.appendChild(p)});
 document.getElementById('exportBtn').disabled=!page;
 renderPreview(page);renderElements(page);
}
function renderPreview(page){
 const el=document.getElementById('preview');el.innerHTML='';if(!page)return;
 const scale=Math.min(1,780/page.width);el.style.width=(page.width*scale)+'px';el.style.height=(page.height*scale)+'px';
 page.elements.forEach(e=>{
  if(e.type==='text'){const s=document.createElement('span');s.className='ptext';s.textContent=e.content;s.style.left=(e.x*scale)+'px';s.style.top=(e.y*scale)+'px';s.style.fontSize=(e.font_size*scale)+'px';el.appendChild(s);}
  if(e.type==='rect'){const r=document.createElement('div');r.className='rect';r.style.left=(e.x*scale)+'px';r.style.top=(e.y*scale)+'px';r.style.width=(e.width*scale)+'px';r.style.height=(e.height*scale)+'px';el.appendChild(r);}
  if(e.type==='line'){const l=document.createElement('div');l.className='line';const dx=(e.x2-e.x1)*scale,dy=(e.y2-e.y1)*scale;l.style.left=(e.x1*scale)+'px';l.style.top=(e.y1*scale)+'px';l.style.width=Math.hypot(dx,dy)+'px';l.style.height=Math.max(1,(e.stroke_width||.7)*scale)+'px';l.style.transform=`rotate(${Math.atan2(dy,dx)}rad)`;el.appendChild(l);}
 });
}
function renderElements(page){
 const root=document.getElementById('elements');root.innerHTML='';if(!page)return;
 page.elements.forEach((e,i)=>{if(e.type!=='text')return;
  const row=document.createElement('div');row.className='element';
  const type=document.createElement('span');type.className='type';type.textContent='文字';
  const content=document.createElement('input');content.value=e.content;content.title='文字内容';content.addEventListener('input',()=>{e.content=content.value;renderPreview(page)});
  const x=document.createElement('input');x.type='number';x.value=Math.round(e.x);x.title='X坐标';x.addEventListener('change',()=>{e.x=Number(x.value);renderPreview(page)});
  const y=document.createElement('input');y.type='number';y.value=Math.round(e.y);y.title='Y坐标';y.addEventListener('change',()=>{e.y=Number(y.value);renderPreview(page)});
  row.append(type,content,x,y);root.appendChild(row);
 });
}
document.getElementById('exportBtn').addEventListener('click',async()=>{
 const page=currentPage();if(!page)return;
 try{const r=await fetch('/api/export-svg',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({page,elements:page.elements})});
 if(!r.ok)throw new Error(await r.text());const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=(docs[selected].filename.replace(/\.[^.]+$/,'')+'_vector.svg');a.click();URL.revokeObjectURL(url);
 }catch(e){alert('SVG 导出失败：'+e.message);}
});
