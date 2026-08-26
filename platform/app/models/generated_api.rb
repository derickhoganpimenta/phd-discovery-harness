# frozen_string_literal: true

class GeneratedApi < ApplicationRecord
  belongs_to :target_system
  belongs_to :discovery_run

  def publish!
    update!(published_at: Time.current)
  end
end
