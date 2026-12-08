import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { App } from './app'
import { loadApi } from './api'
import { errorMessage } from './ui'
import './styles.css'
import './authenticated.css'
import './researcher.css'
import './operations.css'

const root = createRoot(document.getElementById('root')!)
loadApi().then(api => root.render(<BrowserRouter><App api={api} /></BrowserRouter>)).catch(error => {
  root.render(<main className="workspace"><h1>Global Health TRE</h1><p role="alert">{errorMessage(error)}</p></main>)
})
