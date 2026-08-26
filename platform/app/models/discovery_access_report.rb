# frozen_string_literal: true

class DiscoveryAccessReport < ApplicationRecord
  belongs_to :discovery_run
  belongs_to :target_system

  validates :block_type, :remediation_steps, :owner_message, :persisted_at, presence: true
end
