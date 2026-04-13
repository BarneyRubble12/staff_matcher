import { MantineProvider } from '@mantine/core'
import { useLocalStorage } from '@mantine/hooks'
import { Routes, Route } from 'react-router-dom'
import { theme } from './theme/theme'
import { AppShell } from './components/layout/AppShell'
import { OpportunitiesPage } from './pages/OpportunitiesPage'

export default function App() {
  const [colorScheme, setColorScheme] = useLocalStorage<'dark' | 'light'>({
    key: 'staffmatcher-color-scheme',
    defaultValue: 'dark',
  })

  return (
    <MantineProvider theme={theme} forceColorScheme={colorScheme}>
      <AppShell colorScheme={colorScheme} setColorScheme={setColorScheme}>
        <Routes>
          <Route path="/" element={<OpportunitiesPage />} />
          <Route path="/opportunities" element={<OpportunitiesPage />} />
          <Route path="/opportunities/:id" element={<OpportunitiesPage />} />
        </Routes>
      </AppShell>
    </MantineProvider>
  )
}
