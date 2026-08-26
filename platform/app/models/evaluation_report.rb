# frozen_string_literal: true

class EvaluationReport < ApplicationRecord
  belongs_to :target_system
  belongs_to :discovery_run
end
