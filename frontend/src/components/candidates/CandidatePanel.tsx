import { useEffect } from 'react'
import {
  Drawer,
  Stack,
  Group,
  ActionIcon,
  Text,
  Title,
  Divider,
  Badge,
  Skeleton,
  Center,
  Loader,
  Paper,
  Progress,
} from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import { IconArrowLeft, IconUserOff, IconSparkles } from '@tabler/icons-react'
import { useMatchJob } from '../../hooks/useMatchJob'
import { CandidateCard } from './CandidateCard'
import type { Opportunity } from '../../types'

interface CandidatePanelProps {
  opportunity: Opportunity | null
  onClose: () => void
}

export function CandidatePanel({ opportunity, onClose }: CandidatePanelProps) {
  const isMobile = useMediaQuery('(max-width: 768px)')
  const { matches, isLoading, status, progress, startMatching, reset } = useMatchJob()

  // Start matching when opportunity changes
  useEffect(() => {
    if (opportunity?.id) {
      startMatching(opportunity.id, 10)
    } else {
      reset()
    }
  }, [opportunity?.id, startMatching, reset])

  // Handle Escape key
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && opportunity) {
        onClose()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [opportunity, onClose])

  const sortedMatches = matches ? [...matches].sort((a, b) => b.final_score - a.final_score) : []

  return (
    <Drawer
      opened={!!opportunity}
      onClose={onClose}
      position="right"
      size={440}
      withOverlay={isMobile}
      withCloseButton={false}
      lockScroll={false}
      styles={{
        body: {
          padding: 0,
          height: '100%',
        },
        content: {
          background: 'var(--navbar-bg)',
          borderLeft: '1px solid var(--navbar-border)',
        },
      }}
    >
      {opportunity && (
        <Stack gap={0} style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
          {/* Header - Fixed */}
          <Stack gap="sm" p="md" pb="lg" style={{ flexShrink: 0 }}>
            <Group gap="xs">
              <ActionIcon variant="subtle" onClick={onClose}>
                <IconArrowLeft size={18} />
              </ActionIcon>
              <Text size="sm" fw={500}>
                Back
              </Text>
            </Group>

            <div>
              <Title order={3} mb={4}>
                {opportunity.title}
              </Title>
              <Text size="sm" c="dimmed">
                {opportunity.client_name || 'N/A'} · {opportunity.region}
              </Text>
            </div>

            {opportunity.headcount > 1 && (
              <Badge color="gray" variant="outline" size="sm">
                Needs {opportunity.headcount}
              </Badge>
            )}

            <Divider />

            <Group gap="xs">
              {isLoading && <Loader size="xs" />}
              <Text size="xs" tt="uppercase" fw={600} c="dimmed" style={{ letterSpacing: 1 }}>
                {isLoading
                  ? progress || 'Loading candidates...'
                  : `${matches?.length || 0} candidate${matches?.length !== 1 ? 's' : ''} matched`}
              </Text>
            </Group>
            {isLoading && status === 'running' && (
              <Progress value={100} size="xs" animated color="indigo" />
            )}
          </Stack>

          {/* Candidates List - Scrollable */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '0 1rem 1rem 1rem' }}>
            <Stack gap="sm">
              {isLoading ? (
                <>
                  <Paper p="md" radius="lg" withBorder style={{ borderStyle: 'dashed' }}>
                    <Stack align="center" gap="md" py="xl">
                      <Group gap="xs">
                        <IconSparkles 
                          size={24} 
                          className="pulse-animation"
                          style={{ color: 'var(--mantine-color-indigo-5)' }} 
                        />
                        <Loader size="sm" />
                      </Group>
                      <Stack gap="xs" align="center">
                        <Text fw={500} size="sm">
                          {progress || 'Analyzing candidates...'}
                        </Text>
                        <Text size="xs" c="dimmed" ta="center" maw={300}>
                          {status === 'pending' 
                            ? 'Your request is queued and will start shortly.'
                            : 'Our AI is evaluating qualitative fit, experience relevance, and cultural alignment to rank the best matches for this opportunity.'}
                        </Text>
                      </Stack>
                    </Stack>
                  </Paper>
                  <Skeleton height={160} radius="lg" animate />
                  <Skeleton height={160} radius="lg" animate />
                  <Skeleton height={160} radius="lg" animate />
                </>
              ) : !matches || matches.length === 0 ? (
                <Center py="xl">
                  <Stack align="center" gap="md">
                    <IconUserOff size={40} opacity={0.5} />
                    <Text c="dimmed">No candidates matched this opportunity</Text>
                  </Stack>
                </Center>
              ) : (
                sortedMatches.map((match) => (
                  <CandidateCard key={match.consultant_id} match={match} />
                ))
              )}
            </Stack>
          </div>
        </Stack>
      )}
    </Drawer>
  )
}
