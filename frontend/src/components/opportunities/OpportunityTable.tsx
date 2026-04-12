import { useState, useEffect, useRef } from 'react'
import {
  Card,
  Table,
  Group,
  Text,
  Skeleton,
  Center,
  Stack,
  Alert,
  Button,
} from '@mantine/core'
import {
  IconFileSearch,
  IconAlertCircle,
  IconChevronUp,
  IconChevronDown,
  IconSelector,
  IconUsers,
} from '@tabler/icons-react'
import { useOpportunities } from '../../hooks/useOpportunities'
import { UrgencyBadge } from './UrgencyBadge'
import { sortOpportunities } from '../../utils/sorting'
import type { Opportunity, SortField, SortDirection } from '../../types'

interface OpportunityTableProps {
  selectedId: string | null
  onSelectOpportunity: (opportunity: Opportunity) => void
}

interface SortableHeaderProps {
  field: SortField
  children: React.ReactNode
  sortField: SortField | null
  sortDirection: SortDirection | null
  onSort: (field: SortField) => void
}

function SortableHeader({ field, children, sortField, sortDirection, onSort }: SortableHeaderProps) {
  const getSortIcon = () => {
    if (sortField !== field) {
      return <IconSelector size={14} opacity={0.4} />
    }
    return sortDirection === 'asc' ? (
      <IconChevronUp size={14} color="var(--mantine-color-indigo-5)" />
    ) : (
      <IconChevronDown size={14} color="var(--mantine-color-indigo-5)" />
    )
  }

  return (
    <Table.Th>
      <Group
        gap={4}
        style={{ cursor: 'pointer', userSelect: 'none' }}
        onClick={() => onSort(field)}
      >
        <Text size="sm" fw={600}>
          {children}
        </Text>
        {getSortIcon()}
      </Group>
    </Table.Th>
  )
}

export function OpportunityTable({ selectedId, onSelectOpportunity }: OpportunityTableProps) {
  const { data: opportunities, isLoading, isError, error, refetch } = useOpportunities()
  const [sortField, setSortField] = useState<SortField | null>(null)
  const [sortDirection, setSortDirection] = useState<SortDirection | null>(null)
  const [focusedIndex, setFocusedIndex] = useState<number>(-1)
  const tableRef = useRef<HTMLTableElement>(null)

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      if (sortDirection === 'asc') {
        setSortDirection('desc')
      } else if (sortDirection === 'desc') {
        setSortField(null)
        setSortDirection(null)
      }
    } else {
      setSortField(field)
      setSortDirection('asc')
    }
  }

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (!opportunities || opportunities.length === 0) return

      const sortedOpportunities = sortOpportunities(opportunities, sortField, sortDirection)

      if (event.key === 'ArrowDown') {
        event.preventDefault()
        setFocusedIndex((prev) => {
          const next = prev < sortedOpportunities.length - 1 ? prev + 1 : prev
          // Scroll into view
          setTimeout(() => {
            const row = tableRef.current?.querySelector(`tbody tr:nth-child(${next + 1})`)
            row?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
          }, 0)
          return next
        })
      } else if (event.key === 'ArrowUp') {
        event.preventDefault()
        setFocusedIndex((prev) => {
          const next = prev > 0 ? prev - 1 : 0
          // Scroll into view
          setTimeout(() => {
            const row = tableRef.current?.querySelector(`tbody tr:nth-child(${next + 1})`)
            row?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
          }, 0)
          return next
        })
      } else if (event.key === 'Enter' && focusedIndex >= 0) {
        event.preventDefault()
        const opportunity = sortedOpportunities[focusedIndex]
        if (opportunity) {
          onSelectOpportunity(opportunity)
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [opportunities, sortField, sortDirection, focusedIndex, onSelectOpportunity])


  if (isLoading) {
    return (
      <Card padding={0}>
        <Table striped highlightOnHover verticalSpacing="sm">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Urgency</Table.Th>
              <Table.Th>Client</Table.Th>
              <Table.Th>Role</Table.Th>
              <Table.Th>Seniority</Table.Th>
              <Table.Th>Region</Table.Th>
              <Table.Th>Start Date</Table.Th>
              <Table.Th>Headcount</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {Array.from({ length: 8 }).map((_, i) => (
              <Table.Tr key={i}>
                {Array.from({ length: 7 }).map((_, j) => (
                  <Table.Td key={j}>
                    <Skeleton height={20} />
                  </Table.Td>
                ))}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>
    )
  }

  if (isError) {
    return (
      <Alert
        icon={<IconAlertCircle size={16} />}
        title="Error loading opportunities"
        color="red"
        variant="light"
      >
        <Stack gap="sm">
          <Text size="sm">{error?.message || 'An error occurred'}</Text>
          <Button onClick={() => refetch()} size="xs" variant="light">
            Retry
          </Button>
        </Stack>
      </Alert>
    )
  }

  if (!opportunities || opportunities.length === 0) {
    return (
      <Card>
        <Center py="xl">
          <Stack align="center" gap="md">
            <IconFileSearch size={48} opacity={0.5} />
            <Text c="dimmed">No opportunities found</Text>
          </Stack>
        </Center>
      </Card>
    )
  }

  const sortedOpportunities = sortOpportunities(opportunities, sortField, sortDirection)

  return (
    <Card padding={0}>
      <Table ref={tableRef} striped highlightOnHover verticalSpacing="sm" withColumnBorders={false}>
        <Table.Thead>
          <Table.Tr>
            <SortableHeader field="urgency" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Urgency</SortableHeader>
            <SortableHeader field="client_name" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Client</SortableHeader>
            <SortableHeader field="title" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Role</SortableHeader>
            <SortableHeader field="required_seniority" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Seniority</SortableHeader>
            <SortableHeader field="region" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Region</SortableHeader>
            <SortableHeader field="start_date" sortField={sortField} sortDirection={sortDirection} onSort={handleSort}>Start Date</SortableHeader>
            <Table.Th style={{ textAlign: 'center' }}>
              <Text size="sm" fw={600}>Headcount</Text>
            </Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {sortedOpportunities.map((opp, index) => {
            const isSelected = selectedId === opp.id
            const isFocused = focusedIndex === index
            const startDate = new Date(opp.start_date).toLocaleDateString('en-US', {
              month: 'short',
              day: 'numeric',
              year: 'numeric',
            })

            return (
              <Table.Tr
                key={opp.id}
                onClick={() => onSelectOpportunity(opp)}
                style={{
                  cursor: 'pointer',
                  background: isSelected
                    ? 'var(--mantine-color-indigo-light)'
                    : undefined,
                  borderLeft: isSelected
                    ? '3px solid var(--mantine-color-indigo-5)'
                    : '3px solid transparent',
                  outline: isFocused ? '2px solid var(--mantine-color-indigo-5)' : undefined,
                  outlineOffset: isFocused ? '-2px' : undefined,
                }}
              >
                <Table.Td>
                  <UrgencyBadge urgency={opp.urgency} />
                </Table.Td>
                <Table.Td>{opp.client_name || 'N/A'}</Table.Td>
                <Table.Td>
                  <Text fw={500}>{opp.title}</Text>
                </Table.Td>
                <Table.Td>{opp.required_seniority}</Table.Td>
                <Table.Td>{opp.region}</Table.Td>
                <Table.Td>{startDate}</Table.Td>
                <Table.Td style={{ textAlign: 'center' }}>
                  {opp.headcount > 1 ? (
                    <Group gap={4} justify="center">
                      <IconUsers size={16} />
                      <Text size="sm">{opp.headcount}</Text>
                    </Group>
                  ) : (
                    <Text size="sm">1</Text>
                  )}
                </Table.Td>
              </Table.Tr>
            )
          })}
        </Table.Tbody>
      </Table>
    </Card>
  )
}
