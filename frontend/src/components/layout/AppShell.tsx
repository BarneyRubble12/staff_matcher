import {
  AppShell as MantineAppShell,
  Group,
  Text,
  ActionIcon,
  Avatar,
  Divider,
  NavLink,
  Burger,
} from '@mantine/core'
import { useDisclosure, useMediaQuery } from '@mantine/hooks'
import {
  IconUsers,
  IconBriefcase,
  IconSun,
  IconMoon,
} from '@tabler/icons-react'
import { type ReactNode } from 'react'

interface AppShellProps {
  children: ReactNode
  colorScheme: 'dark' | 'light'
  setColorScheme: (scheme: 'dark' | 'light') => void
}

export function AppShell({ children, colorScheme, setColorScheme }: AppShellProps) {
  const [mobileOpened, { toggle: toggleMobile }] = useDisclosure()
  const isMobile = useMediaQuery('(max-width: 768px)')

  const toggleColorScheme = () => {
    setColorScheme(colorScheme === 'dark' ? 'light' : 'dark')
  }

  return (
    <MantineAppShell
      header={{ height: 60 }}
      navbar={{
        width: 260,
        breakpoint: 'sm',
        collapsed: { mobile: !mobileOpened },
      }}
      padding="md"
    >
      <MantineAppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group>
            {isMobile && (
              <Burger opened={mobileOpened} onClick={toggleMobile} size="sm" />
            )}
            <Group gap="xs">
              <IconUsers size={28} style={{ color: 'var(--mantine-color-indigo-5)' }} />
              <Text size="lg" fw={400}>
                Staff<Text component="span" fw={700}>Matcher</Text>
              </Text>
            </Group>
          </Group>

          <Group gap="sm">
            <ActionIcon
              variant="subtle"
              size="lg"
              onClick={toggleColorScheme}
              aria-label="Toggle color scheme"
            >
              {colorScheme === 'dark' ? <IconSun size={20} /> : <IconMoon size={20} />}
            </ActionIcon>

            <Divider orientation="vertical" />

            <Group gap="xs">
              <Avatar size="sm" radius="xl" color="indigo">
                ST
              </Avatar>
              <Text size="sm" c="dimmed">
                Sourcing Team
              </Text>
            </Group>
          </Group>
        </Group>
      </MantineAppShell.Header>

      <MantineAppShell.Navbar
        p="md"
        style={{
          background: 'var(--navbar-bg)',
          borderRight: '1px solid var(--navbar-border)',
        }}
      >
        <MantineAppShell.Section>
          <Text size="xs" c="dimmed" tt="uppercase" fw={600} mb="md">
            StaffMatcher
          </Text>
          <NavLink
            href="/"
            label="Opportunity Matcher"
            leftSection={<IconBriefcase size={20} />}
            active
            variant="filled"
          />
        </MantineAppShell.Section>

        <MantineAppShell.Section grow />

        <MantineAppShell.Section>
          <Text size="xs" c="dimmed">
            v1.0.0
          </Text>
        </MantineAppShell.Section>
      </MantineAppShell.Navbar>

      <MantineAppShell.Main style={{ background: 'var(--app-bg)' }}>
        {children}
      </MantineAppShell.Main>
    </MantineAppShell>
  )
}
