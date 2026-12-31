import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {MantineProvider,Button,Menu,Select,Switch,Modal,Progress,Loader,Alert,TextInput,createTheme} from '@mantine/core'
import {AudioLines,Radio,FileAudio,History,Monitor,Mic,Languages,ChevronDown,Copy,Download,FileText,Play,Square,Settings2,Trash2,LockKeyhole,Check,Plus,FolderOpen,Search,Cpu,Info,Subtitles,ShieldCheck,ArrowLeft,FileUp,AlertCircle} from 'lucide-react'
import '@mantine/core/styles.css'
import './style.css'

const theme=createTheme({fontFamily:'Inter Variable, -apple-system, sans-serif',defaultRadius:'md',primaryColor:'iris',
  colors:{iris:['#f1efff','#e6e2ff','#c8bfff','#ac9aff','#9178fe','#775bee','#6548e2','#553acb','#462bb9','#371d9d']},
  components:{Button:Button.extend({defaultProps:{radius:10}}),Modal:Modal.extend({defaultProps:{radius:18,centered:true,padding:24}})}})
const languages=[['tr','Türkçe'],['auto','Otomatik'],['en','İngilizce'],['de','Almanca'],['fr','Fransızca'],['es','İspanyolca'],['it','İtalyanca'],['ru','Rusça'],['ar','Arapça'],['nl','Felemenkçe'],['ja','Japonca'],['zh','Çince']].map(([value,label])=>({value,label}))
const labels={speakers:'Kişi ayrımı hazırlanıyor',idle:'Hazır',loading:'Model yükleniyor',downloading:'Model indiriliyor',permission:'İzin bekleniyor',live:'Dinleniyor',file:'İşleniyor',finishing:'Tamamlanıyor',done:'Tamamlandı',cancelled:'İptal edildi',error:'Durduruldu'}
const pages={live:'Canlı transkripsiyon',file:'Ses dosyası',history:'Geçmiş'}
const initial={status:'idle',rows:[],seconds:0,busy:false,level:0}
const time=t=>[Math.floor(t/3600),Math.floor(t/60)%60,Math.floor(t)%60].map(n=>String(n).padStart(2,'0')).join(':')
const date=t=>new Date(t).toLocaleString('tr-TR',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
function logo(){
  return <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" fill="#694ce8" rx="12"/>{[7,15,25,13,19,8].map((h,i)=><rect key={i} x={6.6+i*4.7} y={20-h/2} width="3.25" height={h} rx="2" fill={i===4?'#87ffe1':'white'}/>)}</svg>
}
function Wave({active,level}){
  const [env,setEnv]=useState([])
  useEffect(()=>{if(active)setEnv(a=>[...a.slice(-119),level]);else setEnv([])},[active,level])
  return <svg className="wave" aria-hidden="true" viewBox="0 0 600 150" preserveAspectRatio="none">
    <defs><linearGradient id="bars"><stop stopColor="#7369ff" stopOpacity=".35"/><stop offset=".22" stopColor="#9774ff"/><stop offset=".47" stopColor="#b1a1ff"/><stop offset=".74" stopColor="#60c8ff"/><stop offset="1" stopColor="#5bf0de" stopOpacity=".5"/></linearGradient></defs>
    <g fill="url(#bars)">{Array.from({length:120},(_,i)=>{
      let y=i/120
      const g=(c,w)=>Math.exp(-(((y-c)/w)**2))
      const amp=(g(.17,.058)*37+g(.34,.064)*115+g(.46,.047)*46+g(.62,.095)*98+g(.8,.06)*43+g(.94,.035)*13)
      const h=active?3+125*(env[env.length-120+i]||0):3+amp*(.35+.66*Math.pow(Math.sin(i*67.1+Math.sin(i*5)),2))
      return <rect key={i} x={i*5} y={75-h/2} height={h} width="2.65" rx="1.32"/>
    })}</g></svg>
}
function Transcript({rows,busy,status,onCopy,onSave,live}){
  const panel=useRef(null), pinned=useRef(true)
  const confirmed=rows.filter(r=>!r.draft)
  useEffect(()=>{if(panel.current && pinned.current) panel.current.scrollTop=panel.current.scrollHeight},[rows])
  const empty=status==='done'?'Konuşma algılanmadı':busy?(status==='live'?'Konuşma bekleniyor…':labels[status]+'…'):'Transkript burada görünecek'
  return <section className="paper transcript flex flex-col">
    <div className="bar flex items-center justify-between">
      <div className="flex items-center gap-3"><h2>Transkript</h2>{rows.length>0&&<span className="count">{confirmed.reduce((n,r)=>n+r.text.split(/\s+/).length,0)} kelime</span>}</div>
      <div className="flex items-center gap-1">
        <Button color="gray" variant="subtle" size="sm" disabled={!confirmed.length} leftSection={<Copy size={15}/>} onClick={onCopy}>Kopyala</Button>
        <Menu position="bottom-end" shadow="md" width={210}>
          <Menu.Target><Button color="gray" variant="default" size="sm" disabled={!confirmed.length} leftSection={<Download size={16}/>} rightSection={<ChevronDown size={14}/>}>Dışa aktar</Button></Menu.Target>
          <Menu.Dropdown>{[['txt','Metin (.txt)',FileText],['srt','Altyazı (.srt)',Subtitles]].map(([k,l,I])=><Menu.Item key={k} leftSection={<I size={16}/>} onClick={()=>onSave(k)}>{l}</Menu.Item>)}</Menu.Dropdown>
        </Menu>
      </div>
    </div>
    {!rows.length?<div className="empty grow flex flex-col items-center justify-center">
      <div className="illustration">{busy?<Loader type="bars" size={33}/>:<FileText size={34} strokeWidth={1.45}/>}</div>
      <strong>{empty}</strong>
      <p>{status==='done'?'Ses kaynağını ve konuşma dilini kontrol edin.':busy?(status==='speakers'?'Core ML ilk açılışta modeli hazırlarken biraz bekletebilir.':status==='permission'?'Mac’inizdeki sistem sesi iznini onaylayın.':'Konuşma algılandığında metin otomatik olarak güncellenir.'):live?'Katılımcıların iznini aldıktan sonra Başlat’a basın.':'Bir ses dosyası seçip metne dönüştürün.'}</p>
    </div>:<div className="lines grow" ref={panel} onScroll={e=>{let el=e.currentTarget;pinned.current=el.scrollHeight-el.scrollTop-el.clientHeight<55}}>
      {rows.map((row,i)=><div key={row.src+row.start+i} className={'line '+(row.draft?'draft':'')}>
        <time>{time(row.start)}</time><div>{row.src!=='Dosya'&&<b data-source={row.src}>{row.src}{row.draft?' · Taslak':''}</b>}<p>{row.text}</p></div>
      </div>)}</div>}
  </section>
}
function App(){
  const [view,setView]=useState('live'),[state,setState]=useState(initial),[api,setApi]=useState(null)
  const [speakers,setSpeakers]=useState(true)
  const [file,setFile]=useState(null),[lang,setLang]=useState('tr'),[mic,setMic]=useState(false),[save,setSave]=useState(true)
  const [history,setHistory]=useState([]),[doc,setDoc]=useState(null),[search,setSearch]=useState(''),[dialog,setDialog]=useState(''),[toast,setToast]=useState('')
  const [pending,setPending]=useState(false),[err,setErr]=useState('')
  const current=useRef(initial),timer=useRef(0)
  const update=s=>{current.current=s;setState(s)}
  const message=s=>{setToast(s);clearTimeout(timer.current);timer.current=setTimeout(()=>setToast(''),2400)}
  const refresh=async bridge=>setHistory(await bridge.history())
  useEffect(()=>{
    const ready=()=>{const a=window.pywebview?.api;if(a){setApi(a);refresh(a).catch(()=>setErr('Geçmiş yüklenemedi.'))}}
    ready();window.addEventListener('pywebviewready',ready)
    return ()=>window.removeEventListener('pywebviewready',ready)
  },[])
  useEffect(()=>{
    if(!api||!state.busy)return
    let done=false,handle
    async function tick(){
      try{
        const s=await api.state(current.current.rev)
        if(done)return
        update({...current.current,...s})
        if(!s.busy){await refresh(api);return}
      }catch(e){if(!done)setErr('Uygulama bağlantısı kesildi.')}
      if(!done)handle=setTimeout(tick,160)
    }
    tick()
    return ()=>{done=true;clearTimeout(handle)}
  },[api,state.busy])
  async function run(task){
    setPending(true); setErr('')
    try {await task()}catch(e){setErr(e.message||'İşlem tamamlanamadı.')}finally{setPending(false)}
  }
  const locked=state.busy||pending, live=view==='live', old=view==='history'
  function go(k,d=null){if(locked)return;setView(k);setDoc(d);update(initial);setSearch('');setErr('')}
  const choose=()=>run(async()=>{let f=await api.choose();if(f){setFile(f);update(initial)}})
  const openDoc=async id=>{try{go('history',await api.read(id))}catch{setErr('Kayıt açılamadı.')}}
  const start=()=>run(async()=>{const s=await api.start(view,lang,mic,save,live&&speakers);update(s);if(!s.busy)await refresh(api)})
  const stop=()=>run(async()=>{await api.stop()})
  const key=doc?.id||null
  const working=state.busy, finishing=state.status==='finishing'
  const pick=view==='file'&&!file
  const langSelect=<Select aria-label="Konuşma dili" data={languages} value={lang} onChange={v=>setLang(v||lang)} disabled={locked} allowDeselect={false} leftSection={<Languages size={17}/>} rightSection={<ChevronDown size={15}/>} size="sm" w={153}/>
  return <div className="shell flex">
    <aside className="flex flex-col">
      <div className="brand flex items-center gap-3">{logo()}Duyum</div>
      <nav>{[[Radio,'live','Canlı toplantı'],[FileAudio,'file','Ses dosyası'],[History,'history','Geçmiş']].map(([I,k,l])=>
        <button key={k} className={'nav '+(k===view?'selected':'')} disabled={locked} onClick={()=>{if(view!==k||doc)go(k)}} aria-current={k===view?'page':undefined}><I size={19}/>{l}</button>)}</nav>
      <div className="recent grow">
        <h3>Son transkriptler</h3>
        {history.length===0?<p>Tamamlanan transkriptler burada listelenir.</p>:history.slice(0,6).map(item=>
          <button key={item.id} className="recentItem" disabled={locked} onClick={()=>openDoc(item.id)}>{item.kind==='live'?<AudioLines size={17}/>:<FileAudio size={17}/>}<span className="truncate">{item.title}<small>{date(item.date)}</small></span></button>)}
      </div>
      <button className="nav" onClick={()=>setDialog('settings')}><Settings2 size={19}/>Ayarlar</button>
      <div className="privacy flex items-center gap-2"><LockKeyhole size={14}/>Yerel işlem</div>
    </aside>
    <main className="flex flex-col min-w-0 grow">
      <header className="flex items-center justify-between gap-4">
        <div className="min-w-0">{doc&&<button className="back" onClick={()=>go('history')}><ArrowLeft size={14}/> Geçmiş</button>}
          <h1 className="truncate">{doc?.title||pages[view]}</h1>
          <p>{doc?date(doc.date)+'  ·  '+time(doc.seconds):live?'Zoom, Google Meet ve diğer uygulamalardaki konuşmaları yazıya çevirin.':old?'Bu Mac’te saklanan transkriptleriniz.':'Mac’inizden bir ses veya video dosyası seçin.'}</p>
        </div>
        {doc?<Button variant="light" color="red" leftSection={<Trash2 size={16}/>} onClick={()=>setDialog('delete')}>Sil</Button>:<button className="engine" onClick={()=>setDialog('settings')}><Cpu size={16}/>Whisper Large v3 Turbo</button>}
      </header>
      {err||state.error?<Alert color="red" icon={<AlertCircle size={18}/>} withCloseButton onClose={()=>{setErr('');update({...state,error:''})}}>{err||state.error}</Alert>:null}
      {!old&&<section className="paper console">
        {live?<div className="hero flex items-center">
          <div className="clock"><div className="status" role="status"><i className={working?'on':''}/>{labels[state.status]}</div>
          <div className="timer">{time(state.seconds)}</div></div>
          <Wave active={state.status==='live'} level={state.level}/>
        </div>:<div className="fileBox">
          <button disabled={locked} className="choose flex items-center justify-center gap-5 w-full" onClick={choose}>
            <span className="upload">{file?<FileAudio size={25}/>:<FileUp size={25}/>}</span>
            <div className="min-w-0 text-left"><strong className="truncate block">{file?.name||'Ses dosyası seçin'}</strong>
            <p>{file?(file.size/1048576).toFixed(2)+' MB  ·  '+(working?labels[state.status]+'  '+time(state.seconds)+(state.total?' / '+time(state.total):''):'Dosyayı değiştirmek için tıklayın'):'MP3, WAV, M4A, FLAC, OGG, MP4 ve diğer biçimler'}</p></div>
            {!working&&<FolderOpen size={20}/>}
          </button>
          {working&&<Progress size="sm" animated={!state.total} value={state.total?Math.min(100,state.seconds/state.total*100):100}/>}
        </div>}
        <div className="controls flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
          {live&&<Select aria-label="Ses kaynağı" size="sm" disabled={locked} allowDeselect={false} value={mic?'both':'system'} onChange={v=>setMic(v==='both')} leftSection={mic?<Mic size={17}/>:<Monitor size={17}/>} rightSection={<ChevronDown size={15}/>} w={202} data={[{label:'Sistem sesi',value:'system'},{label:'Sistem + mikrofon',value:'both'}]}/>}
          {langSelect}
          </div>
          <Button size="md" h={44} miw={137} disabled={!api||pending||finishing} color={working?'red':'iris'} leftSection={finishing?<Loader size={16}/>:working?<Square size={15} fill="currentColor"/>:pick?<Plus size={18}/>:<Play size={16} fill="currentColor"/>} onClick={working?stop:pick?choose:start}>{working?(live?'Durdur':'İptal et'):pick?'Dosya seç':live?'Başlat':'Metne çevir'}</Button>
        </div>
      </section>}
      {!old&&<div className="helper flex items-center gap-4 justify-between">
        <div className="flex items-center gap-2"><Info size={15}/>{live?(mic?'Toplantıda sessizde olsanız bile mikrofonunuz ve tüm sistem sesleri alınır.':'Tüm sistem sesleri alınır. Kendi sesinizi eklemek için “Sistem + mikrofon”u seçin.'):'Dosyanız Mac’inizde işlenir. Orijinal dosya değişmez.'}</div>
        {live&&<Switch className="speakerSwitch" checked={speakers} disabled={locked} onChange={e=>setSpeakers(e.target.checked)} label="Kişileri ayır" aria-label="Toplantıdaki konuşmacıları ayır"/>}
      </div>}
      {live&&state.warning&&<Alert color="yellow" icon={<AlertCircle size={18}/>}>{state.warning}</Alert>}
      {old&&!doc?<div className="paper archive grow">
        <TextInput placeholder="Başlığa göre ara" aria-label="Geçmişte ara" leftSection={<Search size={17}/>} value={search} onChange={e=>setSearch(e.target.value)}/>
        {history.filter(i=>i.title.toLocaleLowerCase('tr').includes(search.toLocaleLowerCase('tr'))).map(i=><button key={i.id} className="hist flex items-center gap-4" onClick={()=>openDoc(i.id)}>{i.kind==='file'?<FileAudio size={20}/>:<AudioLines size={20}/>}<span className="grow truncate text-left">{i.title}</span><small>{date(i.date)}</small><small>{time(i.seconds)}</small></button>)}
        {!history.some(i=>i.title.toLocaleLowerCase('tr').includes(search.toLocaleLowerCase('tr')))&&<div className="empty flex flex-col items-center justify-center h-4/5"><History size={36}/><strong>{search?'Eşleşen kayıt yok':'Henüz transkript yok'}</strong><p>Canlı toplantı başlatın veya bir dosya seçin.</p></div>}
      </div>:<Transcript key={key||view} rows={doc?.rows||state.rows} live={live} busy={working} status={state.status}
        onCopy={()=>run(async()=>message(await api.copy(key)?'Metin kopyalandı':'Panoya erişilemedi'))} onSave={f=>run(async()=>{if(await api.export(key,f))message('Dosya kaydedildi')})}/>}
      {!old&&<footer className="flex justify-between items-center"><span className="flex gap-2 items-center"><ShieldCheck size={15}/>{save?'Metin geçmişe kaydedilir.':'Geçmişe kaydetme kapalı.'} Ses saklanmaz.</span><button onClick={()=>setDialog('help')}>Nasıl kullanılır?</button></footer>}
    </main>
    <Modal opened={!!dialog} onClose={()=>setDialog('')} title={dialog==='settings'?'Ayarlar':dialog==='delete'?'Transkript silinsin mi?':'Duyum nasıl kullanılır?'} closeButtonProps={{'aria-label':'Kapat'}}>
      {dialog==='settings'?<div className="settings">
        <div className="flex justify-between items-center gap-4"><b>Konuşma dili</b>{langSelect}</div>
        <Switch checked={save} disabled={locked} onChange={e=>setSave(e.target.checked)} label="Geçmişe otomatik kaydet" description="Tamamlanan metinleri yalnızca bu Mac’te tutar."/>
        <p>Bu tercihler uygulama kapanana kadar geçerlidir. Geçmişten bir transkripti açarak silebilirsiniz.</p>
        <hr/><b>MLX Whisper · Large v3 Turbo</b><p>Model Mac’inizde çalışır. İlk indirmeden sonra konuşmalar internet bağlantısı olmadan da işlenebilir.</p>
        <b>FluidAudio · Sortformer v2.1</b><p>Canlı toplantıda “Kişileri ayır” açıkken en fazla dört konuşmacı Core ML ile yerel olarak ayrılır. Mikrofon ayrı bir kanaldır.</p>
      </div>:dialog==='delete'?<><p>Bu metin Mac’inizdeki Duyum geçmişinden kalıcı olarak silinecek.</p><div className="flex justify-end gap-2 mt-6"><Button variant="default" onClick={()=>setDialog('')}>Vazgeç</Button><Button color="red" onClick={()=>run(async()=>{await api.remove(key);await refresh(api);setDialog('');go('history')})}>Sil</Button></div></>:<div className="settings">
        <b>Toplantı sesi</b><p>Katılımcıların iznini alın. Zoom veya Meet’te toplantıyı açın ve Başlat’a basın. Diğer uygulamaların sesleri de dahil olur.</p>
        <b>macOS izinleri</b><p>Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünden Duyum’a izin verin. Gerekirse uygulamayı yeniden açın. Görüntü kaydedilmez.</p>
        <b>Kişileri ayır</b><p>Sortformer, sistem sesinde en fazla dört kişiye oturum boyunca numara verir. Üst üste konuşmalar veya çok kısa yanıtlar yanlış etiketlenebilir. Ses dosyası oluşturulmaz.</p>
        <b>Kendi sesiniz</b><p>“Sistem + mikrofon”u seçin ve mikrofon izni verin. Ayrım açıkken mikrofon “Sen” etiketiyle gösterilir. Toplantı uygulamasında sessizde olsanız bile mikrofonunuz Duyum’da açık kalır.</p>
        <b>Metni kaydetme</b><p>Durdur’a basıp son satırın tamamlanmasını bekleyin. Dışa aktar menüsünden TXT veya SRT seçin.</p></div>}
    </Modal>
    {toast&&<div className="toast" role="status"><Check size={17}/>{toast}</div>}
  </div>
}
createRoot(document.getElementById('root')).render(<MantineProvider theme={theme} forceColorScheme="light"><App/></MantineProvider>)
