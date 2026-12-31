import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {MantineProvider,Button,Menu,Select,Switch,Checkbox,Modal,Progress,Loader,Alert,TextInput,Drawer,SegmentedControl,createTheme} from '@mantine/core'
import {useMediaQuery} from '@mantine/hooks'
import {AudioLines,Radio,FileAudio,History,Monitor,Mic,Languages,ChevronDown,Copy,Download,FileText,FileType,FilePenLine,Play,Square,Settings2,Trash2,PanelLeft,Check,Plus,PanelLeftClose,Search,CircleHelp,Subtitles,ArrowLeft,FileUp,AlertCircle,FolderOpen,MemoryStick,Moon,Sun,Sunset} from 'lucide-react'
import '@mantine/core/styles.css'
import './style.css'
import {mergeTranscript} from './transcript.js'
import {Interface, translations, useText} from './i18n'

const windows = document.documentElement.dataset.platform === 'windows'
const whisperName = windows ? 'whisper.cpp' : 'MLX Whisper'
const theme=createTheme({fontFamily:'Inter Variable, -apple-system, sans-serif',defaultRadius:'md',primaryColor:'iris',
  colors:{iris:['#f1efff','#e6e2ff','#c8bfff','#ac9aff','#9178fe','#775bee','#6548e2','#553acb','#462bb9','#371d9d']},
  components:{Button:Button.extend({defaultProps:{radius:10}}),Modal:Modal.extend({defaultProps:{radius:18,centered:true,padding:24}})}})
const initial={status:'idle',rows:[],seconds:0,busy:false,level:0}
const time=t=>[Math.floor(t/3600),Math.floor(t/60)%60,Math.floor(t)%60].map(n=>String(n).padStart(2,'0')).join(':')
const date=(value,locale)=>new Date(value).toLocaleString(locale,{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
function downloadSize(bytes, locale) {
  const gb = bytes >= 1e9
  return (bytes / (gb ? 1e9 : 1e6)).toLocaleString(locale, {maximumFractionDigits: gb ? 2 : 1}) + (gb ? ' GB' : ' MB')
}
function logo(){
  return <svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" fill="#694ce8" rx="12"/>{[7,15,25,13,19,8].map((h,i)=><rect key={i} x={6.6+i*4.7} y={20-h/2} width="3.25" height={h} rx="2" fill={i===4?'#87ffe1':'white'}/>)}</svg>
}
const themeOptions = t => [
  {value:'light', label:t.light, Icon:Sun},
  {value:'dim', label:t.dim, Icon:Sunset},
  {value:'dark', label:t.dark, Icon:Moon},
]

function Memory({api}) {
  const t = useText()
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
    ? (bytes / 1e9).toLocaleString(t.locale, {minimumFractionDigits:2, maximumFractionDigits:2}) + ' GB'
    : Math.round(bytes / 1e6) + ' MB'
  return <span className="memory" title={t.memoryHint}>
    <MemoryStick size={17}/><span>{t.memory}</span><b aria-label={t.memoryLabel + ' ' + amount}>{amount}</b>
  </span>
}

function Appearance({api, mode, changeMode}) {
  const t = useText()
  const modes = themeOptions(t)
  const {Icon, label} = modes.find(m => m.value === mode)
  return <div className="appearance">
    <Menu position="top-start" width={184} shadow="sm">
      <Menu.Target>
        <button className="themeButton" aria-label={t.themePicker + ' ' + label} title={t.theme + ' · ' + label}>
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

// Keep unchanged blocks out of React reconciliation during long meetings.
const LineBlock = React.memo(function LineBlock({rows}) {
  const t = useText()
  return rows.map((row, i) => (
    <article key={row.src + row.start + i} className={'line' + (row.draft ? ' draft' : '')}>
      <div className="lineMeta">
        {row.src !== 'Dosya' && <b data-source={row.src}>{t.source(row.src)}</b>}
        <time>{time(row.start)}</time>
        {row.draft && <span>{t.draft}</span>}
      </div>
      <p>{row.text}</p>
    </article>
  ))
}, (a, b) => a.rows.length === b.rows.length && a.rows.every((row, i) => row === b.rows[i]))

const TranscriptLines = React.memo(function TranscriptLines({rows}) {
  const blocks = []
  for (let i = 0; i < rows.length; i += 64) {
    blocks.push(<LineBlock key={i} rows={rows.slice(i, i + 64)}/>)
  }
  return blocks
})

function Transcript({rows, busy, status, level, onCopy, onSave, children, file, omitTime, setOmitTime, micOnly}) {
  const t = useText()
  const panel = useRef(null)
  const pinned = useRef(true)
  const hasText = rows.some(row => !row.draft)
  useEffect(() => {
    const el = panel.current
    if (el && pinned.current) el.scrollTop = el.scrollHeight
  }, [rows])

  let empty = file ? t.fileEmpty : t.ready
  if (status === 'done') empty = t.noSpeech
  if (busy) empty = status === 'live' ? t.listening : t.status[status] + '…'
  if (status === 'permission') empty = micOnly ? t.allowMic : t.allowAudio

  return <section className="transcript" aria-label={t.transcript}>
    {rows.length ? (
      <div className="lines" ref={panel} tabIndex={0} aria-label={t.transcriptText}
        onScroll={({currentTarget: el}) => {
          pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 55
        }}>
        <TranscriptLines rows={rows}/>
      </div>
    ) : (
      <div className="empty" role="status">
        {!file && <Waveform level={status === 'live' ? level : 0}/>}
        <strong>{busy && status !== 'live' && <Loader size={16}/>}{empty}</strong>
        {!file && !busy && status !== 'done' && <p>{t.startHint}</p>}
      </div>
    )}
    <footer className="actions">
      {children}
      <div className="outputButtons" role="group" aria-label={t.actions}>
        <Button variant="subtle" color="gray" disabled={!hasText} leftSection={<Copy size={16}/>} onClick={onCopy}>
          {t.copy}
        </Button>
        <Menu position="top-end" shadow="sm" width={248}>
          <Menu.Target>
            <Button variant="subtle" color="gray" disabled={!hasText}
              leftSection={<Download size={16}/>} rightSection={<ChevronDown size={14}/>}>
              {t.export}
            </Button>
          </Menu.Target>
          <Menu.Dropdown>
            <Menu.Item leftSection={<FileType size={16}/>} onClick={() => onSave('pdf')}>{t.pdf}</Menu.Item>
            <Menu.Item leftSection={<FilePenLine size={16}/>} onClick={() => onSave('rtf')}>{t.rtf}</Menu.Item>
            <Menu.Item leftSection={<FileText size={16}/>} onClick={() => onSave('txt')}>{t.txt}</Menu.Item>
            <Menu.Item leftSection={<Subtitles size={16}/>} disabled={omitTime} onClick={() => onSave('srt')}>
              {t.srt}
              {omitTime && <small className="block">{t.srtTiming}</small>}
            </Menu.Item>
            <Menu.Divider/>
            <Menu.Item closeMenuOnClick={false} onClick={() => setOmitTime(value => !value)}
              renderRoot={props => <button {...props} role="menuitemcheckbox" aria-checked={omitTime}/>}
              leftSection={<Checkbox.Indicator size="xs" checked={omitTime} aria-hidden="true"/>}>
              {t.omitTime}
            </Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </div>
    </footer>
  </section>
}

function Sidebar({view, locked, navigate, showDialog}) {
  const t = useText()
  return <nav id="navigation" aria-label={t.mainMenu}>
    <div className="brand">{logo()}Duyum</div>
    {[[Radio,'live',t.live],[FileAudio,'file',t.file],[History,'history',t.history]].map(([Icon,k,label]) =>
      <button key={k} className="nav" disabled={locked} onClick={() => navigate(k)}
        aria-current={k === view ? 'page' : undefined}>
        <Icon size={18}/>{label}
      </button>
    )}
    <div className="navBottom">
      <button className="nav" onClick={() => showDialog('help')}><CircleHelp size={18}/>{t.help}</button>
      <button className="nav" onClick={() => showDialog('settings')}><Settings2 size={18}/>{t.settings}</button>
    </div>
    <small className="appVersion">{t.version} {document.documentElement.dataset.version}</small>
  </nav>
}

function App({mode, setMode, setLanguage}){
  const t = useText()
  const modes = themeOptions(t)
  const [menuOpen,setMenuOpen]=useState(true)
  const [omitTime,setOmitTime]=useState(false)
  const compact=useMediaQuery('(max-width: 1060px)')
  const [view,setView]=useState('live'),[state,setState]=useState(initial),[api,setApi]=useState(null)
  const [speakers,setSpeakers]=useState(!windows)
  const [fileSpeakers,setFileSpeakers]=useState(false)
  const [liveMode,setLiveMode]=useState(document.documentElement.dataset.liveMode || 'optimized')
  const [engine,setEngine]=useState(document.documentElement.dataset.engine || 'whisper')
  const [model,setModel]=useState(null)
  const [downloading,setDownloading]=useState(false)
  const [modelError,setModelError]=useState('')
  const [modeError,setModeError]=useState('')
  const [file,setFile]=useState(null),[lang,setLang]=useState('tr'),[audioSource,setAudioSource]=useState('system'),[save,setSave]=useState(true)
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
      refresh(bridge).catch(() => setErr(t.historyError))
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
        update(mergeTranscript(current.current, s))
        if(!s.busy){await refresh(api);return}
      }catch(e){if(!done)setErr(t.connectionError)}
      if(!done)handle=setTimeout(tick,160)
    }
    tick()
    return ()=>{done=true;clearTimeout(handle)}
  },[api,state.busy,t])
  async function run(task){
    setPending(true); setErr('')
    try {await task()}catch(e){setErr(e.message||t.actionError)}finally{setPending(false)}
  }
  async function changeLanguage(next) {
    if (next === t.language) return
    setModeError('')
    setPending(true)
    try {
      const {error, warning} = await api.set_ui_language(next)
      document.documentElement.lang = next
      setLanguage(next)
      if (!current.current.busy && (current.current.error || current.current.warning)) {
        update({...current.current, error: current.current.error && error, warning})
      }
      setErr('')
      setToast('')
    } catch {
      setModeError(t.localeError)
    } finally {
      setPending(false)
    }
  }
  useEffect(() => {
    if (!api || dialog !== 'settings' || downloading) return
    let cancelled = false
    setModel(null)
    setModelError(error => error === 'modelError' ? '' : error)
    api.model_info(lang).then(info => {
      if (!cancelled) setModel(info)
    }).catch(() => {
      if (!cancelled) setModelError('modelError')
    })
    return () => { cancelled = true }
  }, [api, dialog, engine, lang, downloading, state.busy, state.status === 'downloading'])

  async function changeEngine(next) {
    if (next === engine) return
    setPending(true)
    setModelError('')
    try {
      await api.set_engine(next)
      if (next === 'tinyasr' && lang === 'auto') setLang('tr')
      setEngine(next)
    } catch {
      setModelError('engineError')
    } finally {
      setPending(false)
    }
  }

  async function downloadModel() {
    setDownloading(true)
    setModelError('')
    try {
      setModel(await api.download_model(lang))
    } catch {
      setModelError('downloadError')
    } finally {
      setDownloading(false)
    }
  }

  async function changeLiveMode(next) {
    setModeError('')
    setPending(true)
    try {
      await api.set_live_mode(next)
      setLiveMode(next)
    } catch {
      setModeError(t.modeError)
    } finally {
      setPending(false)
    }
  }
  async function changeMode(next) {
    if (mode === next) return
    document.documentElement.dataset.theme = next
    setMode(next)
    try { await api.set_theme(next) }
    catch { setErr(t.themeError) }
  }
  const appearance = <Appearance api={api} mode={mode} changeMode={changeMode}/>
  const locked=state.busy||pending||downloading, live=view==='live', old=view==='history'
  function go(k,d=null){if(locked)return;setView(k);setDoc(d);update(initial);setSearch('');setErr('');setToast('')}
  const choose=()=>run(async()=>{let f=await api.choose();if(f){setFile(f);update(initial)}})
  const openDoc=async id=>{try{go('history',await api.read(id))}catch{setErr(t.readError)}}
  const start=()=>run(async()=>{setModelError('');const s=await api.start(view,lang,audioSource,save,live ? speakers : fileSpeakers);update(s);if(!s.busy)await refresh(api)})
  const stop=()=>run(async()=>{await api.stop()})
  const key=doc?.id||null
  const working=state.busy, finishing=state.status==='finishing'
  const pick=view==='file'&&!file
  const speakerSwitch = <Switch className="speakerSwitch" checked={live ? speakers : fileSpeakers}
    disabled={locked} label={t.diarize}
    onChange={e => (live ? setSpeakers : setFileSpeakers)(e.target.checked)}/>
  const langSelect = <Select aria-label={t.speechLanguage} className="language"
    data={engine === 'tinyasr' ? t.languages.filter(item => item.value !== 'auto') : t.languages} maxDropdownHeight={154} comboboxProps={{middlewares:{flip:true,shift:true,size:true}}}
    value={lang} onChange={v => {setLang(v || lang);setModelError('')}} disabled={locked} allowDeselect={false}
    leftSection={<Languages size={17}/>} rightSection={<ChevronDown size={14}/>}/>
  const primary = <Button className={working ? 'primary' : 'primary ready'} disabled={!api || pending || downloading || finishing}
    color={working ? 'red' : 'iris'} onClick={working ? stop : pick ? choose : start}
    leftSection={finishing ? <Loader size={15}/> : working ? <Square size={13} fill="currentColor"/> :
      pick ? <Plus size={16}/> : <Play size={14} fill="currentColor"/>}>
    {working ? (live ? t.stop : t.cancel) : pick ? t.choose : live ? t.start : t.transcribe}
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
  const toggleLabel = menuOpen ? t.hideMenu : t.showMenu
  const matches = old && !doc ? history.filter(i => t.title(i).toLocaleLowerCase(t.locale).includes(search.toLocaleLowerCase(t.locale))) : []

  return <div className="shell">
    {compact ? (
      <Drawer opened={menuOpen} onClose={() => setMenuOpen(false)} position="left" size={238}
        withCloseButton={false} padding={0} overlayProps={{opacity:.18}} aria-label={t.navigation}>
        <button className="menuToggle dismiss" aria-label={t.hideMenu} onClick={() => setMenuOpen(false)}>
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
          <h1 className="sr-only">{t.transcription}</h1>
          <div className="session">
            {primary}
            <time className="timer" role="timer" aria-label={t.elapsed}>{time(state.seconds)}</time>
          </div>
          {speakerSwitch}
          <div className="preferences">
            {langSelect}
            <Select aria-label={t.audioSource} className="source"
              disabled={locked} allowDeselect={false} value={audioSource}
              onChange={v => v && setAudioSource(v)}
              leftSection={audioSource === 'system' ? <Monitor size={17}/> : <Mic size={17}/>}
              rightSection={<ChevronDown size={14}/>} comboboxProps={{width:200,position:'bottom-end'}}
              data={[{label:t.system,value:'system'}, {label:t.both,value:'both'}, {label:t.micOnly,value:'microphone'}]}/>
          </div>
        </> : <>
          {doc && <button className="menuToggle" aria-label={t.back} onClick={() => go('history')}><ArrowLeft size={18}/></button>}
          <h1 className="truncate">{doc ? t.title(doc) : (old ? t.history : t.file)}</h1>
          {old && !doc && <Button variant="default" className="openFolder" ml="auto"
            leftSection={<FolderOpen size={17}/>} disabled={!api || pending}
            onClick={() => run(() => api.open_history_folder())}>{t.openFolder}</Button>}
          {doc && <Button ml="auto" variant="subtle" color="red" leftSection={<Trash2 size={16}/>} onClick={() => setDialog('delete')}>{t.delete}</Button>}
          {!old && <>
            {speakerSwitch}
            <div className="preferences">{langSelect}{primary}</div>
          </>}
        </>}
      </header>
      {downloading && !dialog && <Alert icon={<Loader size={16}/>}>{t.status.downloading}…</Alert>}
      {modelError && !dialog && <Alert color="red" withCloseButton closeButtonLabel={t.close}
        onClose={() => setModelError('')}>{t[modelError]}</Alert>}
      {(err || state.error) && <Alert color="red" icon={<AlertCircle size={18}/>} withCloseButton
        closeButtonLabel={t.close} onClose={() => {setErr('');update({...state,error:''})}}>{err || state.error}</Alert>}
      {!old && state.warning && <Alert color="yellow" icon={<AlertCircle size={18}/>}>{state.warning}</Alert>}

      {view === 'file' && <div className="fileBox">
        <button disabled={locked || !api} className="choose" onClick={choose}>
          {file ? <FileAudio size={21}/> : <FileUp size={21}/>}
          <span className="min-w-0">
            <strong className="truncate block">{file?.name || t.pickFile}</strong>
            <small>{file ? (file.size/1048576).toLocaleString(t.locale,{minimumFractionDigits:2,maximumFractionDigits:2})+' MB · '+(working ? t.status[state.status]+' '+time(state.seconds)+(state.total ? ' / '+time(state.total) : '') : t.changeFile) : 'MP3, WAV, M4A, FLAC, MP4, MOV'}</small>
          </span>
        </button>
        {working && <Progress size="xs" animated={!state.total} value={state.total ? Math.min(100,state.seconds/state.total*100) : 100}/>}
      </div>}

      {old && !doc ? <section className="transcript">
        <div className="archive">
        <TextInput placeholder={t.searchTitle} aria-label={t.searchHistory} leftSection={<Search size={17}/>}
          value={search} onChange={e => setSearch(e.target.value)}/>
        {matches.map(i => <button key={i.id} className="hist" onClick={() => openDoc(i.id)}>
          {i.kind === 'file' ? <FileAudio size={18}/> : <AudioLines size={18}/>}
          <span className="grow truncate text-left">{t.title(i)}</span><small>{date(i.date,t.locale)}</small><small>{time(i.seconds)}</small>
        </button>)}
        {!matches.length && <div className="empty"><History size={26}/>{search ? t.noMatch : t.noHistory}</div>}
        </div>
        <footer className="actions">{appearance}<small>{t.count(matches.length)}</small></footer>
      </section> : <Transcript key={key || view} rows={doc?.rows || state.rows}
        busy={working} status={state.status} level={state.level || 0} file={view === 'file'}
        micOnly={live && audioSource === 'microphone'} omitTime={omitTime} setOmitTime={setOmitTime}
        onCopy={() => run(async () => message(await api.copy(key) ? t.copied : t.clipboardError))}
        onSave={f => run(async () => {if(await api.export(key,f,omitTime))message(t.saved)})}>{appearance}</Transcript>}
    </main>
    <Modal opened={!!dialog} onClose={()=>setDialog('')} title={dialog==='settings'?t.settings:dialog==='delete'?t.confirmDelete:t.helpTitle} closeButtonProps={{'aria-label':t.close}}>
      {dialog==='settings'?<div className="settings">
        <b>{t.interfaceLanguage}</b>
        <SegmentedControl aria-label={t.interfaceLanguage} fullWidth disabled={!api || pending}
          value={t.language} onChange={changeLanguage}
          data={[{value:'tr',label:'Türkçe'},{value:'en',label:'English'}]}/>
        <b>{t.recognition}</b>
        <SegmentedControl aria-label={t.recognition} fullWidth disabled={!api || locked}
          value={engine} onChange={changeEngine} data={[
            {value:'whisper',label:whisperName}, {value:'tinyasr',label:'TinyASR'}]}/>
        <div className="flex justify-between items-center gap-4"><b>{t.speechLanguage}</b>{langSelect}</div>
        <div className="modelPanel" role="status">
          <div>
            <b>{engine === 'tinyasr' ? 'TinyASR' : whisperName}{model && ' · ' + model.name}</b>
            <small>{downloading || state.status === 'downloading' ? t.status.downloading + '…'
              : !model ? '…' : model.ready ? t.installed
              : t.notInstalled + ' · ' + downloadSize(model.size, t.locale)}</small>
          </div>
          {downloading || state.status === 'downloading' ? <Loader size={18}/>
            : model?.ready ? <Check size={18} aria-hidden="true"/>
            : model && <Button leftSection={<Download size={15}/>} size="xs" disabled={locked}
                onClick={downloadModel}>{t.download}</Button>}
        </div>
        {modelError && <Alert color="red">{t[modelError]}</Alert>}
        <p>{engine === 'tinyasr' && t.smallHint + ' '}{model && !model.ready ? t.autoDownload : t.modelHint}</p>
        <b>{t.liveMode}</b>
        <SegmentedControl aria-label={t.liveMode} fullWidth disabled={!api || locked}
          value={liveMode} onChange={changeLiveMode}
          data={[{value:'standard',label:t.standard},{value:'optimized',label:t.optimized}]}/>
        <p>{liveMode==='optimized'
          ? t.optimizedHint
          : t.standardHint}
          {working && ' ' + t.stopFirst}</p>
        {modeError && <Alert color="red">{modeError}</Alert>}
        <b>{t.appearance}</b>
        <SegmentedControl aria-label={t.theme} fullWidth value={mode} onChange={changeMode}
          data={modes.map(({value,label}) => ({value,label}))}/>
        <Switch checked={save} disabled={locked} onChange={e=>setSave(e.target.checked)} label={t.autoSave} description={t.saveHint}/>
        <p>{t.preferencesHint}</p>
        <hr/>
        <b>{windows ? 'ONNX Runtime' : 'FluidAudio'} · Sortformer v2.1</b><p>{t.speakersHint}</p>
      </div>:dialog==='delete'?<><p>{t.deleteHint}</p><div className="flex justify-end gap-2 mt-6"><Button variant="default" onClick={()=>setDialog('')}>{t.dismiss}</Button><Button color="red" onClick={()=>run(async()=>{await api.remove(key);await refresh(api);setDialog('');go('history')})}>{t.delete}</Button></div></>:<div className="settings">
        <b>{t.meetingAudio}</b><p>{t.meetingHelp}</p>
        <b>{t.permissions}</b><p>{t.permissionsHelp}</p>
        <b>{t.diarize}</b><p>{t.labelsHelp}</p>
        <b>{t.yourVoice}</b><p>{t.micHelp}</p>
        <b>{t.saveText}</b><p>{t.saveHelp}</p></div>}
    </Modal>
    {toast&&<div className="toast" role="status"><Check size={17}/>{toast}</div>}
  </div>
}
function Root() {
  const [language, setLanguage] = useState(document.documentElement.lang === 'en' ? 'en' : 'tr')
  const [mode, setMode] = useState(document.documentElement.dataset.theme || 'light')
  return <MantineProvider theme={theme} forceColorScheme={mode === 'light' ? 'light' : 'dark'}>
    <Interface.Provider value={translations[language]}>
      <App mode={mode} setMode={setMode} setLanguage={setLanguage}/>
    </Interface.Provider>
  </MantineProvider>
}
createRoot(document.getElementById('root')).render(<Root/>)
