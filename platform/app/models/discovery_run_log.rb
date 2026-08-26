# frozen_string_literal: true

class DiscoveryRunLog < ApplicationRecord
  belongs_to :discovery_run

  enum :level, { info: 0, warn: 1, error: 2 }
end
