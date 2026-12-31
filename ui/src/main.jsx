import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {MantineProvider,Button,Menu,Select,Switch,Modal,Progress,Loader,Alert,TextInput,Drawer,SegmentedControl,createTheme} from '@mantine/core'
import {useMediaQuery} from '@mantine/hooks'
import {AudioLines,Radio,FileAudio,History,Monitor,Mic,Languages,ChevronDown,Copy,Download,FileText,Play,Square,Settings2,Trash2,PanelLeft,Check,Plus,PanelLeftClose,Search,CircleHelp,Subtitles,ArrowLeft,FileUp,AlertCircle,FolderOpen,MemoryStick,Moon,Sun,Sunset} from 'lucide-react'
import '@mantine/core/styles.css'
import './style.css'

const theme=createTheme({fontFamily:'Inter Variable, -apple-system, sans-serif',defaultRadius:'md',primaryColor:'iris',
  colors:{iris:['#f1efff','#e6e2ff','#c8bfff','#ac9aff','#9178fe','#775bee','#6548e2','#553acb','#462bb9','#371d9d']},
  components:{Button:Button.extend({defaultProps:{radius:10}}),Modal:Modal.extend({defaultProps:{radius:18,centered:true,padding:24}})}})
const languages=[['tr','Türkçe'],['auto','Otomatik'],['en','İngilizce'],['de','Almanca'],['fr','Fransızca'],['es','İspanyolca'],['it','İtalyanca'],['ru','Rusça'],['ar','Arapça'],['nl','Felemenkçe'],['ja','Japonca'],['zh','Çince']].map(([value,label])=>({value,label}))
const labels={speakers:'Kişi ayrımı hazırlanıyor',idle:'Hazır',loading:'Model yükleniyor',downloading:'Model indiriliyor',permission:'İzin bekleniyor',live:'Dinleniyor',file:'İşleniyor',finishing:'Tamamlanıyor',done:'Tamamlandı',cancelled:'İptal edildi',error:'Durduruldu'}
const initial={status:'idle',rows:[],seconds:0,busy:false,level:0}
const time=t=>[Math.floor(t/3600),Math.floor(t/60)%60,Math.floor(t)%60].map(n=>String(n).padStart(2,'0')).join(':')
const date=t=>new Date(t).toLocaleString('tr-TR',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
function logo(){
  return <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" fill="#694ce8" rx="12"/>{[7,15,25,13,19,8].map((h,i)=><rect key={i} x={6.6+i*4.7} y={20-h/2} width="3.25" height={h} rx="2" fill={i===4?'#87ffe1':'white'}/>)}</svg>
}
const modes = [
  {value:'light', label:'Açık', Icon:Sun},
  {value:'dim', label:'Hafif karanlık', Icon:Sunset},
  {value:'dark', label:'Karanlık', Icon:Moon},
]

function Memory({api}) {
  const [bytes, setBytes] = useState(null)
  useEffect(() => {
    if (!api) return
    let active = true, handle
    async function measure() {
      let value = null
      try { value = await api.memory_bytes() } catch { /* Retry on the next sample. */ }
      if (!active) return
      setBytes(value)
      handle = setTimeout(measure, 2500)
    }
    measure()
    return () => { active = false; clearTimeout(handle) }
  }, [api])
  const amount = bytes == null ? '—' : bytes >= 1e9
    ? (bytes / 1e9).toLocaleString('tr-TR', {minimumFractionDigits:2, maximumFractionDigits:2}) + ' GB'
    : Math.round(bytes / 1e6) + ' MB'
  return <span className="memory" title="Duyum ve doğrudan başlattığı yardımcı süreçlerin bellek kullanımı">
    <MemoryStick size={17}/><span>Bellek</span><b aria-label={'Bellek kullanımı ' + amount}>{amount}</b>
  </span>
}

function Appearance({api, mode, changeMode}) {
  const {Icon, label} = modes.find(m => m.value === mode)
  return <div className="appearance">
    <Menu position="top-start" width={184} shadow="sm">
      <Menu.Target>
        <button className="themeButton" aria-label={'Tema seç, etkin tema ' + label} title={'Tema · ' + label}>
          <Icon size={18}/>
        </button>
      </Menu.Target>
      <Menu.Dropdown>
        {modes.map(({value, label, Icon}) =>
          <Menu.Item key={value} leftSection={<Icon size={16}/>} data-mode={value}
            rightSection={value === mode && <Check size={16}/>} onClick={() => changeMode(value)}>
            {label}
          </Menu.Item>)}
      </Menu.Dropdown>
    </Menu>
    <span className="separator" aria-hidden="true"/>
    <Memory api={api}/>
  </div>
}

const waveHalf = [3,5,8,4,10,16,9,7,19,31,18,12,26,48,27,14,35,58,39,22]
function Waveform({level}) {
  return <svg className="waveform" viewBox="0 0 288 72" aria-hidden="true">
    {[...waveHalf,66,...waveHalf.slice().reverse()].map((h,i) =>
      <rect key={i} x={2 + 7*i} y={36 - h/2} width="4" height={h} rx="2"
        opacity={1 - Math.abs(i-20)*.043}
        style={{transform:'scaleY(' + (1 + level * Math.cos(i * 2) * .64) + ')'}}/>)}
  </svg>
}

function Transcript({rows, busy, status, level, onCopy, onSave, children, file}) {
  const panel = useRef(null)
  const pinned = useRef(true)
  const hasText = rows.some(row => !row.draft)
  useEffect(() => {
    const el = panel.current
    if (el && pinned.current) el.scrollTop = el.scrollHeight
  }, [rows])

  let empty = file ? 'Transkript burada görünecek' : 'Transkripsiyona hazır'
  if (status === 'done') empty = 'Konuşma algılanmadı'
  if (busy) empty = status === 'live' ? 'Konuşma bekleniyor…' : labels[status] + '…'
  if (status === 'permission') empty = 'Mac’inizde sistem sesi iznini onaylayın.'

  return <section className="transcript" aria-label="Transkript">
    {rows.length ? (
      <div className="lines" ref={panel} tabIndex={0} aria-label="Transkript metni"
        onScroll={({currentTarget: el}) => {
          pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 55
        }}>
        {rows.map((row, i) => (
          <article key={row.src + row.start + i} className={'line' + (row.draft ? ' draft' : '')}>
            <div className="lineMeta">
              {row.src !== 'Dosya' && <b data-source={row.src}>{row.src}</b>}
              <time>{time(row.start)}</time>
              {row.draft && <span>Taslak</span>}
            </div>
            <p>{row.text}</p>
          </article>
        ))}
      </div>
    ) : (
      <div className="empty" role="status">
        {!file && <Waveform level={status === 'live' ? level : 0}/>}
        <strong>{busy && status !== 'live' && <Loader size={16}/>}{empty}</strong>
        {!file && !busy && status !== 'done' && <p>Başlat’a bastığınızda konuşmalar burada görünecek.</p>}
      </div>
    )}
    <footer className="actions">
      {children}
      <div className="outputButtons" role="group" aria-label="Transkript işlemleri">
        <Button variant="subtle" color="gray" disabled={!hasText} leftSection={<Copy size={16}/>} onClick={onCopy}>
          Kopyala
        </Button>
        <Menu position="top-end" shadow="sm" width={184}>
          <Menu.Target>
            <Button variant="subtle" color="gray" disabled={!hasText}
              leftSection={<Download size={16}/>} rightSection={<ChevronDown size={14}/>}>
              Dışa aktar
            </Button>
          </Menu.Target>
          <Menu.Dropdown>
            <Menu.Item leftSection={<FileText size={16}/>} onClick={() => onSave('txt')}>Metin (.txt)</Menu.Item>
            <Menu.Item leftSection={<Subtitles size={16}/>} onClick={() => onSave('srt')}>Altyazı (.srt)</Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </div>
    </footer>
  </section>
}

function Sidebar({view, locked, navigate, showDialog}) {
  return <nav id="navigation" aria-label="Ana menü">
    <div className="brand">{logo()}Duyum</div>
    {[[Radio,'live','Canlı toplantı'],[FileAudio,'file','Ses dosyası'],[History,'history','Geçmiş']].map(([Icon,k,label]) =>
      <button key={k} className="nav" disabled={locked} onClick={() => navigate(k)}
        aria-current={k === view ? 'page' : undefined}>
        <Icon size={18}/>{label}
      </button>
    )}
    <div className="navBottom">
      <button className="nav" onClick={() => showDialog('help')}><CircleHelp size={18}/>Nasıl kullanılır?</button>
      <button className="nav" onClick={() => showDialog('settings')}><Settings2 size={18}/>Ayarlar</button>
    </div>
  </nav>
}

function App({mode, setMode}){
  const [menuOpen,setMenuOpen]=useState(false)
  const compact=useMediaQuery('(max-width: 1060px)')
  const [view,setView]=useState('live'),[state,setState]=useState(initial),[api,setApi]=useState(null)
  const [speakers,setSpeakers]=useState(true)
  const [liveMode,setLiveMode]=useState(document.documentElement.dataset.liveMode || 'standard')
  const [modeError,setModeError]=useState('')
  const [file,setFile]=useState(null),[lang,setLang]=useState('tr'),[mic,setMic]=useState(false),[save,setSave]=useState(true)
  const [history,setHistory]=useState([]),[doc,setDoc]=useState(null),[search,setSearch]=useState(''),[dialog,setDialog]=useState(''),[toast,setToast]=useState('')
  const [pending,setPending]=useState(false),[err,setErr]=useState('')
  const current=useRef(initial),timer=useRef(0)
  const update=s=>{current.current=s;setState(s)}
  const message=s=>{setToast(s);clearTimeout(timer.current);timer.current=setTimeout(()=>setToast(''),2400)}
  const refresh=async bridge=>setHistory(await bridge.history())
  useEffect(()=>{
    function ready() {
      // PyWebView exposes an empty api object before registering Python methods.
      const bridge = window.pywebview?.api
      if (typeof bridge?.history !== 'function') return
      window.removeEventListener('pywebviewready', ready)
      setApi(bridge)
      refresh(bridge).catch(() => setErr('Geçmiş yüklenemedi.'))
    }
    window.addEventListener('pywebviewready', ready)
    ready()
    return () => window.removeEventListener('pywebviewready', ready)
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
  async function changeLiveMode(next) {
    setModeError('')
    setPending(true)
    try {
      await api.set_live_mode(next)
      setLiveMode(next)
    } catch {
      setModeError('Çalışma modu kaydedilemedi. Lütfen tekrar deneyin.')
    } finally {
      setPending(false)
    }
  }
  async function changeMode(next) {
    if (mode === next) return
    document.documentElement.dataset.theme = next
    setMode(next)
    try { await api.set_theme(next) }
    catch { setErr('Tema değişti ancak tercih kaydedilemedi.') }
  }
  const appearance = <Appearance api={api} mode={mode} changeMode={changeMode}/>
  const locked=state.busy||pending, live=view==='live', old=view==='history'
  function go(k,d=null){if(locked)return;setView(k);setDoc(d);update(initial);setSearch('');setErr('');setToast('')}
  const choose=()=>run(async()=>{let f=await api.choose();if(f){setFile(f);update(initial)}})
  const openDoc=async id=>{try{go('history',await api.read(id))}catch{setErr('Kayıt açılamadı.')}}
  const start=()=>run(async()=>{const s=await api.start(view,lang,mic,save,live&&speakers);update(s);if(!s.busy)await refresh(api)})
  const stop=()=>run(async()=>{await api.stop()})
  const key=doc?.id||null
  const working=state.busy, finishing=state.status==='finishing'
  const pick=view==='file'&&!file
  const langSelect = <Select aria-label="Konuşma dili" className="language" data={languages} maxDropdownHeight={154} comboboxProps={{middlewares:{flip:true,shift:true,size:true}}}
    value={lang} onChange={v => setLang(v || lang)} disabled={locked} allowDeselect={false}
    leftSection={<Languages size={17}/>} rightSection={<ChevronDown size={14}/>}/>
  const primary = <Button className={working ? 'primary' : 'primary ready'} disabled={!api || pending || finishing}
    color={working ? 'red' : 'iris'} onClick={working ? stop : pick ? choose : start}
    leftSection={finishing ? <Loader size={15}/> : working ? <Square size={13} fill="currentColor"/> :
      pick ? <Plus size={16}/> : <Play size={14} fill="currentColor"/>}>
    {working ? (live ? 'Durdur' : 'İptal et') : pick ? 'Dosya seç' : live ? 'Başlat' : 'Metne çevir'}
  </Button>
  const sidebar = <Sidebar view={view} locked={locked}
    navigate={next => {
      if (next !== view || doc) go(next)
      if (compact) setMenuOpen(false)
    }}
    showDialog={name => {
      if (compact) setMenuOpen(false)
      setDialog(name)
    }}/>
  const toggleLabel = menuOpen ? 'Menüyü kapat' : 'Menüyü aç'
  const matches = old && !doc ? history.filter(i => i.title.toLocaleLowerCase('tr').includes(search.toLocaleLowerCase('tr'))) : []

  return <div className="shell">
    {compact ? (
      <Drawer opened={menuOpen} onClose={() => setMenuOpen(false)} position="left" size={238}
        withCloseButton={false} padding={0} overlayProps={{opacity:.18}} aria-label="Gezinme">
        <button className="menuToggle dismiss" aria-label="Menüyü kapat" onClick={() => setMenuOpen(false)}>
          <PanelLeftClose size={19}/>
        </button>
        {sidebar}
      </Drawer>
    ) : menuOpen && <aside>{sidebar}</aside>}
    <main>
      <header className={'toolbar ' + view}>
        <button className="menuToggle" title={toggleLabel} aria-label={toggleLabel}
          aria-controls={menuOpen ? 'navigation' : undefined} aria-expanded={menuOpen}
          onClick={() => setMenuOpen(open => !open)}>
          {menuOpen ? <PanelLeftClose size={20}/> : <PanelLeft size={20}/>}
        </button>
        <span className="separator" aria-hidden="true"/>
        {live ? <>
          <h1 className="sr-only">Canlı transkripsiyon</h1>
          <div className="session">
            {primary}
            <time className="timer" role="timer" aria-label="Geçen süre">{time(state.seconds)}</time>
          </div>
          <Switch className="speakerSwitch" checked={speakers} disabled={locked}
            onChange={e => setSpeakers(e.target.checked)} label="Kişileri ayır"/>
          <div className="preferences">
            {langSelect}
            <Select aria-label="Ses kaynağı" className={mic ? 'source withMic' : 'source'}
              disabled={locked} allowDeselect={false} value={mic ? 'both' : 'system'}
              onChange={v => setMic(v === 'both')} leftSection={mic ? <Mic size={17}/> : <Monitor size={17}/>}
              rightSection={<ChevronDown size={14}/>} comboboxProps={{width:200,position:'bottom-end'}}
              data={[{label:'Sistem sesi',value:'system'}, {label:'Sistem + mikrofon',value:'both'}]}/>
          </div>
        </> : <>
          {doc && <button className="menuToggle" aria-label="Geçmişe dön" onClick={() => go('history')}><ArrowLeft size={18}/></button>}
          <h1 className="truncate">{doc?.title || (old ? 'Geçmiş' : 'Ses dosyası')}</h1>
          {old && !doc && <Button variant="default" className="openFolder" ml="auto"
            leftSection={<FolderOpen size={17}/>} disabled={!api || pending}
            onClick={() => run(() => api.open_history_folder())}>Klasörü aç</Button>}
          {doc && <Button ml="auto" variant="subtle" color="red" leftSection={<Trash2 size={16}/>} onClick={() => setDialog('delete')}>Sil</Button>}
          {!old && <div className="preferences">{langSelect}{primary}</div>}
        </>}
      </header>
      {(err || state.error) && <Alert color="red" icon={<AlertCircle size={18}/>} withCloseButton
        onClose={() => {setErr('');update({...state,error:''})}}>{err || state.error}</Alert>}
      {live && state.warning && <Alert color="yellow" icon={<AlertCircle size={18}/>}>{state.warning}</Alert>}

      {view === 'file' && <div className="fileBox">
        <button disabled={locked || !api} className="choose" onClick={choose}>
          {file ? <FileAudio size={21}/> : <FileUp size={21}/>}
          <span className="min-w-0">
            <strong className="truncate block">{file?.name || 'Bir ses dosyası seçin'}</strong>
            <small>{file ? (file.size/1048576).toFixed(2)+' MB · '+(working ? labels[state.status]+' '+time(state.seconds)+(state.total ? ' / '+time(state.total) : '') : 'Dosyayı değiştir') : 'MP3, WAV, M4A, FLAC, MP4, MOV'}</small>
          </span>
        </button>
        {working && <Progress size="xs" animated={!state.total} value={state.total ? Math.min(100,state.seconds/state.total*100) : 100}/>}
      </div>}

      {old && !doc ? <section className="transcript">
        <div className="archive">
        <TextInput placeholder="Başlığa göre ara" aria-label="Geçmişte ara" leftSection={<Search size={17}/>}
          value={search} onChange={e => setSearch(e.target.value)}/>
        {matches.map(i => <button key={i.id} className="hist" onClick={() => openDoc(i.id)}>
          {i.kind === 'file' ? <FileAudio size={18}/> : <AudioLines size={18}/>}
          <span className="grow truncate text-left">{i.title}</span><small>{date(i.date)}</small><small>{time(i.seconds)}</small>
        </button>)}
        {!matches.length && <div className="empty"><History size={26}/>{search ? 'Eşleşen kayıt yok' : 'Henüz transkript yok'}</div>}
        </div>
        <footer className="actions">{appearance}<small>{matches.length} kayıt</small></footer>
      </section> : <Transcript key={key || view} rows={doc?.rows || state.rows}
        busy={working} status={state.status} level={state.level || 0} file={view === 'file'}
        onCopy={() => run(async () => message(await api.copy(key) ? 'Metin kopyalandı' : 'Panoya erişilemedi'))}
        onSave={f => run(async () => {if(await api.export(key,f))message('Dosya kaydedildi')})}>{appearance}</Transcript>}
    </main>
    <Modal opened={!!dialog} onClose={()=>setDialog('')} title={dialog==='settings'?'Ayarlar':dialog==='delete'?'Transkript silinsin mi?':'Duyum nasıl kullanılır?'} closeButtonProps={{'aria-label':'Kapat'}}>
      {dialog==='settings'?<div className="settings">
        <b>Canlı transkripsiyon modu</b>
        <SegmentedControl aria-label="Canlı transkripsiyon modu" fullWidth disabled={!api || locked}
          value={liveMode} onChange={changeLiveMode}
          data={[{value:'standard',label:'Standart'},{value:'optimized',label:'Optimize'}]}/>
        <p>{liveMode==='optimized'
          ? 'Ses analizi ve metne çevirme paralel çalışır. Taslaklar daha sık güncellenir ve güç tüketimi artabilir.'
          : 'Ses analizi ve metne çevirme sırayla çalışır. Taslaklar yaklaşık 2 saniyede bir güncellenir.'}
          {working && ' Modu değiştirmek için oturumu durdurun.'}</p>
        {modeError && <Alert color="red">{modeError}</Alert>}
        <b>Görünüm</b>
        <SegmentedControl aria-label="Tema" fullWidth value={mode} onChange={changeMode}
          data={modes.map(({value,label}) => ({value,label}))}/>
        <div className="flex justify-between items-center gap-4"><b>Konuşma dili</b>{langSelect}</div>
        <Switch checked={save} disabled={locked} onChange={e=>setSave(e.target.checked)} label="Geçmişe otomatik kaydet" description="Tamamlanan metinleri yalnızca bu Mac’te tutar."/>
        <p>Mod ve tema tercihleriniz kaydedilir. Dil ve otomatik kayıt ayarları bu oturum için geçerlidir.</p>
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
function Root() {
  const [mode, setMode] = useState(document.documentElement.dataset.theme || 'light')
  return <MantineProvider theme={theme} forceColorScheme={mode === 'light' ? 'light' : 'dark'}>
    <App mode={mode} setMode={setMode}/>
  </MantineProvider>
}
createRoot(document.getElementById('root')).render(<Root/>)
