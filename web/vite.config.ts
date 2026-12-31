import fs from 'node:fs'
import path from 'node:path'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

function serveMarimoNotebookDev(): Plugin {
  const notebookIndexPath = path.resolve(__dirname, 'public/notebook/index.html')

  return {
    name: 'infrapulse-serve-marimo-notebook-dev',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const rawUrl = req.url ?? ''
        const [pathname, search] = rawUrl.split('?')

        if (pathname === '/notebook') {
          const suffix = search ? `?${search}` : ''
          res.statusCode = 302
          res.setHeader('Location', `/notebook/${suffix}`)
          res.end()
          return
        }

        if (pathname === '/notebook/' || pathname === '/notebook/index.html') {
          if (fs.existsSync(notebookIndexPath)) {
            res.statusCode = 200
            res.setHeader('Content-Type', 'text/html; charset=utf-8')
            res.end(fs.readFileSync(notebookIndexPath, 'utf-8'))
            return
          }

          res.statusCode = 503
          res.setHeader('Content-Type', 'text/html; charset=utf-8')
          res.end(
            '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Notebook not built</title></head>' +
              '<body style="font-family:system-ui,sans-serif;padding:2rem;max-width:40rem;margin:auto">' +
              '<h1>Marimo WASM notebook is not built yet</h1>' +
              '<p>Run <code>uv run infrapulse export-notebook</code> from the repository root, then reload this page.</p>' +
              '</body></html>'
          )
          return
        }

        next()
      })
    },
  }
}

export default defineConfig({
  base: './',
  build: {
    rollupOptions: {
      output: {
        manualChunks: (id) => {
          if (/\/node_modules\/(zrender|tslib)\//.test(id)) return 'zrender'
          if (id.includes('/node_modules/echarts/')) return 'echarts'
          if (/\/node_modules\/(react|react-dom|scheduler)\//.test(id)) return 'react'
        },
      },
    },
  },
  plugins: [react(), tailwindcss(), serveMarimoNotebookDev()],
})
