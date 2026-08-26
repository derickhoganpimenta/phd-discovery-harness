# frozen_string_literal: true

class Observation < ApplicationRecord
  belongs_to :discovery_run
end
