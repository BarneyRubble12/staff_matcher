import { useState } from 'react'
import {
  Card,
  Text,
  Group,
  Badge,
  Progress,
  Stack,
  Button,
  Box,
  Table,
} from '@mantine/core'
import {
  IconCircleCheck,
  IconClock,
  IconCalendarEvent,
  IconCalendarOff,
  IconChevronDown,
  IconChevronUp,
} from '@tabler/icons-react'
import type { MatchResult } from '../../types'

interface CandidateCardProps {
  match: MatchResult
}

export function CandidateCard({ match }: CandidateCardProps) {
  const [rationaleOpen, setRationaleOpen] = useState(false)
  const [showAllGaps, setShowAllGaps] = useState(false)

  const scorePercent = Math.round(match.final_score * 100)
  const scoreColor =
    scorePercent >= 70
      ? 'green'
      : scorePercent >= 40
      ? 'orange'
      : 'red'

  // Clean up gaps - remove "MISSING SKILL: " prefix
  const cleanGaps = match.gaps.map((gap) => 
    gap.replace(/^MISSING SKILL:\s*/i, '').replace(/^MISSING CERT:\s*/i, '')
  )
  const displayedGaps = showAllGaps ? cleanGaps : cleanGaps.slice(0, 5)
  const hasMoreGaps = cleanGaps.length > 5

  // Extract matched skills from dimension_scores
  const skillDetails = match.dimension_scores.skill_match?.details || {}
  const matchedSkills = (skillDetails.matched_skills as string[]) || []
  const displayedMatchedSkills = matchedSkills.slice(0, 5)
  const hasMoreMatchedSkills = matchedSkills.length > 5

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return null
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    })
  }

  const getAvailabilityIcon = () => {
    switch (match.availability_status) {
      case 'Available':
        return <IconCircleCheck size={16} style={{ color: 'var(--mantine-color-green-5)' }} />
      case 'Available Soon':
        return <IconClock size={16} style={{ color: 'var(--mantine-color-orange-5)' }} />
      case 'On Assignment':
        return <IconCalendarEvent size={16} style={{ color: 'var(--mantine-color-orange-5)' }} />
      case 'On Leave':
        return <IconCalendarOff size={16} style={{ color: 'var(--mantine-color-orange-5)' }} />
      default:
        return <IconClock size={16} style={{ color: 'var(--mantine-color-gray-5)' }} />
    }
  }

  const getAvailabilityText = () => {
    const date = formatDate(match.available_date)
    switch (match.availability_status) {
      case 'Available':
        return date ? `Available ${date}` : 'Available'
      case 'Available Soon':
        return date ? `Available Soon - ${date}` : 'Available Soon'
      case 'On Assignment':
        return date ? `Until ${date}` : 'On Assignment'
      case 'On Leave':
        return date ? `Until ${date}` : 'On Leave'
      default:
        return match.availability_status
    }
  }


  return (
    <Card
      radius="lg"
      withBorder
      padding="md"
      style={{
        transition: 'background 120ms',
      }}
      styles={{
        root: {
          '&:hover': {
            background: 'var(--mantine-color-default-hover)',
          },
        },
      }}
    >
      <Stack gap="sm">
        {/* Header: Name, Seniority, Score */}
        <Group justify="space-between" align="flex-start">
          <Group gap="xs">
            <Text fw={600} size="md">
              {match.consultant_name}
            </Text>
          </Group>
          <Text fw={700} size="xl" c={scoreColor}>
            {scorePercent}%
          </Text>
        </Group>

        {/* Progress Bar */}
        <Progress value={scorePercent} size={6} radius="xl" color={scoreColor} />

        {/* Matched Skills */}
        {matchedSkills.length > 0 && (
          <div>
            <Text size="xs" tt="uppercase" fw={600} c="dimmed" mb={4}>
              Matched Skills
            </Text>
            <Group gap={4}>
              {displayedMatchedSkills.map((skill, idx) => (
                <Badge key={idx} color="green" variant="light" size="sm">
                  {skill}
                </Badge>
              ))}
              {hasMoreMatchedSkills && (
                <Badge color="gray" variant="subtle" size="sm">
                  +{matchedSkills.length - 5} more
                </Badge>
              )}
            </Group>
          </div>
        )}

        {/* Gaps */}
        <div>
          <Text size="xs" tt="uppercase" fw={600} c="dimmed" mb={4}>
            Missing Skills
          </Text>
          {match.gaps.length > 0 ? (
            <Group gap={4}>
              {displayedGaps.map((gap, idx) => (
                <Badge key={idx} color="red" variant="light" size="sm">
                  {gap}
                </Badge>
              ))}
              {hasMoreGaps && !showAllGaps && (
                <Badge
                  color="gray"
                  variant="subtle"
                  size="sm"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setShowAllGaps(true)}
                >
                  +{match.gaps.length - 5} more
                </Badge>
              )}
            </Group>
          ) : (
            <Text size="sm" c="dimmed">
              No gaps identified
            </Text>
          )}
        </div>

        {/* Availability */}
        <div>
          <Text size="xs" tt="uppercase" fw={600} c="dimmed" mb={4}>
            Availability
          </Text>
          <Group gap="xs">
            {getAvailabilityIcon()}
            <Text size="sm" c="dimmed">
              {getAvailabilityText()}
            </Text>
          </Group>
        </div>

        {/* Rationale Collapsible */}
        <div>
          <Button
            variant="subtle"
            size="xs"
            color="gray"
            leftSection={rationaleOpen ? <IconChevronUp size={14} /> : <IconChevronDown size={14} />}
            onClick={() => setRationaleOpen(!rationaleOpen)}
          >
            {rationaleOpen ? 'Hide rationale' : 'View rationale'}
          </Button>

          {rationaleOpen && (
            <Stack gap="md" mt="sm">
              {/* Rationale Text */}
              <Box
                pl="sm"
                style={{
                  borderLeft: '2px solid var(--mantine-color-indigo-4)',
                }}
              >
                <Text size="sm" c="dimmed" fs="italic">
                  {match.overall_rationale}
                </Text>
              </Box>

              {/* Score Breakdown */}
              <div>
                <Text size="xs" tt="uppercase" fw={600} c="dimmed" mb="xs">
                  Score Breakdown
                </Text>
                <Table withTableBorder={false} withColumnBorders={false}>
                  <Table.Tbody>
                    {Object.entries(match.dimension_scores).map(([key, dimension]) => (
                      <Table.Tr key={key}>
                        <Table.Td w={100}>
                          <Text size="sm" tt="capitalize">
                            {key.replace('_', ' ')}
                          </Text>
                        </Table.Td>
                        <Table.Td style={{ flexGrow: 1 }}>
                          <Progress
                            value={dimension.score * 100}
                            size={4}
                            color={
                              dimension.score >= 0.7
                                ? 'green'
                                : dimension.score >= 0.4
                                ? 'orange'
                                : 'red'
                            }
                          />
                        </Table.Td>
                        <Table.Td w={40} style={{ textAlign: 'right' }}>
                          <Text size="sm">{Math.round(dimension.score * 100)}%</Text>
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </div>
            </Stack>
          )}
        </div>
      </Stack>
    </Card>
  )
}
