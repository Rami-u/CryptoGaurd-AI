import { createRoot } from 'react-dom/client'
import { App } from './App'
import './styles.css'

// File paths enter through the desktop's chooser so drops cannot navigate the window.
window.addEventListener('dragover', (event) => event.preventDefault())
window.addEventListener('drop', (event) => event.preventDefault())

createRoot(document.getElementById('root')!).render(<App />)
