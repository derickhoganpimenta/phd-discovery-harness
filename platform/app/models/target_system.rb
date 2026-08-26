# frozen_string_literal: true

class TargetSystem < ApplicationRecord
  belongs_to :owner, class_name: "User"
  has_many :discovery_runs, dependent: :destroy
  has_many :generated_apis, dependent: :destroy
  has_many :api_keys, dependent: :destroy
  has_many :evaluation_reports, dependent: :destroy

  encrypts :target_login_email, :target_login_password, deterministic: true

  enum :access_mode, { target_auth: 0, restricted: 1, target_auth_and_key: 2 }
  enum :api_host_mode, { platform_default: 0, custom: 1 }
  enum :status, {
    pending: 0,
    discovering: 1,
    ready: 2,
    failed: 3,
    blocked: 4
  }

  validates :slug, presence: true, uniqueness: true,
            format: { with: /\A[a-z0-9]+(?:-[a-z0-9]+)*\z/ }
  validates :normalized_url, presence: true, uniqueness: true
  validates :name, presence: true
  validates :custom_api_host, presence: true, if: :custom?
  validate :target_auth_fields_consistency

  before_validation :normalize_target_auth_fields, on: :create
  before_validation :normalize_target_auth_fields, on: :update

  before_validation :normalize_url_fields, on: :create
  before_validation :generate_slug, on: :create
  before_validation :ensure_dns_token, if: :custom?

  scope :owned_by, ->(user) { where(owner: user) }

  def to_param
    slug
  end

  def latest_discovery_run
    discovery_runs.order(created_at: :desc).first
  end

  def active_generated_api
    generated_apis.order(published_at: :desc).first
  end

  def api_base_url
    host = custom? && dns_verified_at.present? ? custom_api_host : ENV.fetch("API_HOST", "api.localhost")
    prefix = (custom_api_path_prefix || "/{slug}").gsub("{slug}", slug)
    port = ENV.fetch("CADDY_PORT", "8080")
    scheme_host = host.include?("localhost") ? "http://#{host}:#{port}" : "https://#{host}"
    "#{scheme_host}#{prefix}"
  end

  def swagger_url
    "#{api_base_url}/docs"
  end

  def postman_url
    "#{api_base_url}/postman.json"
  end

  def target_auth_configured?
    target_login_email.present? || target_login_password.present? || target_login_url.present?
  end

  def postman_collection
    api = active_generated_api
    return unless api

    api.runtime_manifest["postman_collection"].presence ||
      PostmanCollectionBuilder.build(
        slug: slug,
        openapi: api.openapi_spec,
        base_url: postman_api_base_url,
        requires_platform_key: restricted? || target_auth_and_key?,
        target_requires_login: target_auth_configured?
      )
  end

  def postman_api_base_url
    uri = URI.parse(api_base_url)
    port_suffix = uri.port && ! [ 80, 443 ].include?(uri.port) ? ":#{uri.port}" : ""
    "#{uri.scheme}://#{uri.host}#{port_suffix}"
  end

  def dns_instructions
    <<~TXT
      # DNS records required for custom API domain
      Type: CNAME
      Name: #{custom_api_host}
      Value: gateway.phddiscoveryharness.com
      TTL: 300

      # Verification (recommended)
      Type: TXT
      Name: _phd-verify.#{custom_api_host}
      Value: phd-verify=#{dns_verification_token}
    TXT
  end

  private

  def normalize_url_fields
    return if normalized_url.blank?

    uri = URI.parse(normalized_url.strip)
    uri.scheme ||= "http"
    uri.path = "" if uri.path == "/"
    self.normalized_url = uri.normalize.to_s.chomp("/")
  rescue URI::InvalidURIError
    errors.add(:normalized_url, "is not a valid URL")
  end

  def generate_slug
    return if slug.present?

    host = URI.parse(normalized_url).host.to_s.gsub(".", "-")
    self.slug = host.presence || "target-#{SecureRandom.hex(4)}"
  end

  def ensure_dns_token
    self.dns_verification_token ||= SecureRandom.hex(16)
  end

  def normalize_target_auth_fields
    self.target_login_email = target_login_email.presence
    self.target_login_password = target_login_password.presence
    self.target_login_url = target_login_url.presence
  end

  def target_auth_fields_consistency
    return unless target_auth_configured?

    errors.add(:target_login_email, "can't be blank when target login is configured") if target_login_email.blank?
    errors.add(:target_login_password, "can't be blank when target login is configured") if target_login_password.blank?
    errors.add(:target_login_url, "can't be blank when target login is configured") if target_login_url.blank?
  end
end
