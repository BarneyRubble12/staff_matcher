import { useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Container, Title, Text, Stack } from '@mantine/core'
import { OpportunityTable } from '../components/opportunities/OpportunityTable'
import { CandidatePanel } from '../components/candidates/CandidatePanel'
import { useOpportunities } from '../hooks/useOpportunities'
import type { Opportunity } from '../types'

export function OpportunitiesPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: opportunities } = useOpportunities()

  // Derive selected opportunity from URL
  const selectedOpportunity = id && opportunities
    ? opportunities.find((opp) => opp.id === id) || null
    : null

  // Update document title
  useEffect(() => {
    if (selectedOpportunity) {
      document.title = `${selectedOpportunity.title} @ ${selectedOpportunity.client_name || 'Client'} · StaffMatcher`
    } else {
      document.title = 'Opportunities · StaffMatcher'
    }
  }, [selectedOpportunity])

  // Redirect if ID in URL but opportunity not found
  useEffect(() => {
    if (id && opportunities && !selectedOpportunity) {
      navigate('/', { replace: true })
    }
  }, [id, opportunities, selectedOpportunity, navigate])

  const handleSelectOpportunity = (opportunity: Opportunity) => {
    navigate(`/opportunities/${opportunity.id}`)
  }

  const handleClosePanel = () => {
    navigate('/')
  }

  return (
    <>
      <Container size="xl" px="xl" py="lg">
        <Stack gap="md">
          <div>
            <Title order={2}>Opportunity Matcher</Title>
            <Text c="dimmed" size="sm">
              Select an opportunity to view matched candidates
            </Text>
          </div>

          <OpportunityTable
            selectedId={selectedOpportunity?.id || null}
            onSelectOpportunity={handleSelectOpportunity}
          />
        </Stack>
      </Container>

      <CandidatePanel
        opportunity={selectedOpportunity}
        onClose={handleClosePanel}
      />
    </>
  )
}
