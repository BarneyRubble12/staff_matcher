Feature: Basic Consultant Matching
  As a staffing coordinator
  I want to match consultants to opportunities
  So that I can find the best candidates for open roles

  Scenario: Perfect skill match with available consultant
    Given an opportunity requiring "Python" and "AWS" skills
    And a consultant with "Python" and "AWS" skills
    And the consultant has "Available" status
    When I request matches for the opportunity
    Then the consultant should be in the top 3 matches
    And the skill match score should be above 0.8
    And the overall match score should be above 0.7

  Scenario: Partial skill match
    Given an opportunity requiring "Python", "AWS", and "Docker" skills
    And a consultant with "Python" and "AWS" skills
    And the consultant has "Available" status
    When I request matches for the opportunity
    Then the consultant should be in the results
    And the skill match score should be between 0.5 and 0.8
    And the gaps should include "Docker"

  Scenario: Consultant on notice period is excluded
    Given an opportunity requiring "Python" skills
    And a consultant with "Python" skills
    And the consultant has "Notice Period" status
    When I request matches for the opportunity
    Then the consultant should not be in the results

  Scenario: Seniority mismatch reduces score
    Given an opportunity requiring "Senior" seniority
    And a consultant with "Mid-level" seniority
    And the consultant has matching skills
    And the consultant has "Available" status
    When I request matches for the opportunity
    Then the seniority score should be below 0.6
    And the overall match score should be reduced

  Scenario: Required certification match
    Given an opportunity requiring "AWS Certified Solutions Architect" certification
    And a consultant with "AWS Certified Solutions Architect" certification
    And the consultant has matching skills
    And the consultant has "Available" status
    When I request matches for the opportunity
    Then the certification match score should be 1.0
    And the overall match score should be above 0.7

  Scenario: Missing required certification
    Given an opportunity requiring "PMP" certification
    And a consultant without "PMP" certification
    And the consultant has matching skills
    And the consultant has "Available" status
    When I request matches for the opportunity
    Then the certification match score should be 0.0
    And the gaps should include "PMP"
