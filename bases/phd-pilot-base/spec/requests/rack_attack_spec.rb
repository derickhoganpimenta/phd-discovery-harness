# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Rate limiting", type: :request do
  around do |example|
    previous_enabled = Rack::Attack.enabled
    previous_store = Rack::Attack.cache.store

    Rack::Attack.enabled = true
    Rack::Attack.cache.store = ActiveSupport::Cache::MemoryStore.new
    Rack::Attack.reset!

    example.run
  ensure
    Rack::Attack.reset!
    Rack::Attack.enabled = previous_enabled
    Rack::Attack.cache.store = previous_store
  end

  describe "sign-in attempts" do
    it "throttles repeated failed logins from the same IP" do
      5.times do
        post session_path, params: { email: "unknown@example.com", password: "wrong" }
        expect(response).to have_http_status(:unprocessable_entity)
      end

      post session_path, params: { email: "unknown@example.com", password: "wrong" }

      expect(response).to have_http_status(:too_many_requests)
      expect(response.headers["Retry-After"]).to be_present
      expect(response.headers["Location"]).to eq("/session/new?rate_limited=1")
    end

    it "shows a rate-limit message on the sign-in page" do
      6.times do
        post session_path, params: { email: "unknown@example.com", password: "wrong" }
      end

      get "/session/new?rate_limited=1"

      expect(response).to have_http_status(:ok)
      expect(response.body).to include("Too many sign-in attempts")
    end

    it "throttles repeated attempts against the same email address" do
      10.times do |index|
        post session_path,
          params: { email: "target@example.com", password: "wrong" },
          env: { "REMOTE_ADDR" => "10.0.0.#{index + 1}" }
      end

      post session_path,
        params: { email: "target@example.com", password: "wrong" },
        env: { "REMOTE_ADDR" => "10.0.0.99" }

      expect(response).to have_http_status(:too_many_requests)
    end
  end

  describe "mutating requests" do
    before { sign_in_as(:operator) }

    it "throttles bursts of write requests from the same IP" do
      30.times do |index|
        post members_path, params: {
          member: {
            first_name: "Burst",
            last_name: "User#{index}",
            email: "burst#{index}@example.com",
            phone: "555-0000",
            status: "active"
          }
        }
        expect(response).to have_http_status(:redirect).or have_http_status(:unprocessable_entity)
      end

      post members_path, params: {
        member: {
          first_name: "Blocked",
          last_name: "User",
          email: "blocked@example.com",
          phone: "555-0001",
          status: "active"
        }
      }

      expect(response).to have_http_status(:too_many_requests)
      expect(response.body).to include("Too many requests")
    end
  end

  describe "health check" do
    it "does not rate limit the health endpoint" do
      10.times { get "/up" }

      expect(response).to have_http_status(:ok)
    end
  end

  private

  def sign_in_as(fixture_name)
    user = users(fixture_name)
    post session_path, params: { email: user.email, password: "password123" }
  end
end
