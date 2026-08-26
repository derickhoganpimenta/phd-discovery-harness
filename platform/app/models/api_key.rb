# frozen_string_literal: true

class ApiKey < ApplicationRecord
  belongs_to :user
  belongs_to :target_system

  validates :name, :token_digest, :token_prefix, presence: true

  scope :active, -> { where(revoked_at: nil) }

  def self.generate_for!(user:, target_system:, name:)
    raw = SecureRandom.hex(32)
    create!(
      user: user,
      target_system: target_system,
      name: name,
      token_digest: Digest::SHA256.hexdigest(raw),
      token_prefix: raw.first(8)
    )
    raw
  end

  def self.authenticate(raw_token)
    active.find_by(token_digest: Digest::SHA256.hexdigest(raw_token))
  end

  def revoke!
    update!(revoked_at: Time.current)
  end
end
