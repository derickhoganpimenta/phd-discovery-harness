# frozen_string_literal: true

class GeneratedApiSmokeSeeder
  SLUG = "smoke-pilot"
  LOGIN_EMAIL = "operator@pilot.local"
  LOGIN_PASSWORD = "password123"

  def self.run!(url: ENV.fetch("SMOKE_TARGET_URL", "http://smoke-target:3000"))
    new(url: url).run
  end

  def initialize(url:)
    @url = url.to_s.chomp("/")
  end

  def run
    owner = seed_owner
    target = seed_target(owner)
    run = seed_run(target)
    seed_generated_api(target, run)
    target
  end

  private

  def seed_owner
    user = User.find_or_initialize_by(email: "ci-smoke@harness.local")
    user.name = "CI Smoke"
    user.password = "password123" if user.new_record? || user.password_digest.blank?
    user.save!
    user
  end

  def seed_target(owner)
    target = TargetSystem.find_or_initialize_by(slug: SLUG)
    target.assign_attributes(
      owner: owner,
      name: "Smoke Pilot",
      normalized_url: @url,
      target_login_email: LOGIN_EMAIL,
      target_login_password: LOGIN_PASSWORD,
      target_login_url: "#{@url}/session/new",
      ui_surface_hint: :spa,
      browser_channel: :chromium,
      status: :ready
    )
    target.save!
    target
  end

  def seed_run(target)
    run = target.discovery_runs.order(:id).first || target.discovery_runs.build(exploration_level: 2)
    run.update!(status: :completed, started_at: Time.current, finished_at: Time.current)
    run
  end

  def seed_generated_api(target, run)
    api = run.generated_api || run.build_generated_api(target_system: target)
    api.update!(
      target_system: target,
      openapi_spec: openapi_spec,
      runtime_manifest: runtime_manifest,
      published_at: Time.current
    )
    api
  end

  def openapi_spec
    {
      "openapi" => "3.0.0",
      "info" => { "title" => "Smoke Pilot API", "version" => "1.0.0" },
      "paths" => {
        "/#{SLUG}/v1/members" => { "get" => { "summary" => "member.list" } },
        "/#{SLUG}/v1/class_sessions" => { "get" => { "summary" => "class_session.list" } }
      }
    }
  end

  def runtime_manifest
    {
      "adapter" => "browser",
      "ui_profile" => "spa",
      "postman_collection" => {
        "info" => { "name" => "Smoke Pilot", "schema" => "https://schema.getpostman.com/json/collection/v2.1.0/collection.json" },
        "item" => [ { "name" => "members" } ]
      },
      "operations" => {
        "member.list" => op("GET", "members", "/api/members"),
        "member.view" => op("GET", "members/{id}", "/api/members/{id}"),
        "member.create" => op("POST", "members", "/api/members"),
        "member.update" => op("PATCH", "members/{id}", "/api/members/{id}"),
        "class_session.list" => op("GET", "class_sessions", "/api/class_sessions"),
        "class_session.create" => op("POST", "class_sessions", "/api/class_sessions"),
        "class_session.update" => op("PATCH", "class_sessions/{id}", "/api/class_sessions/{id}"),
        "class_session.cancel" => op("PATCH", "class_sessions/{id}/cancel", "/api/class_sessions/{id}/cancel")
      }
    }
  end

  def op(method, rel_path, target_path)
    {
      "name" => rel_path,
      "method" => method,
      "path" => "/#{SLUG}/v1/#{rel_path}",
      "target_path" => "/#{rel_path}",
      "networkDiscovery" => { "target_path" => target_path }
    }
  end
end
