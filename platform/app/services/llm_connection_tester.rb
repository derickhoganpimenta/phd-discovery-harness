# frozen_string_literal: true

require "net/http"
require "json"

class LlmConnectionTester
  def self.test(settings)
    return { ok: false, error: "missing api key" } unless settings.llm_configured?

    uri = URI(settings.llm_api_base.presence || "https://api.openai.com/v1/chat/completions")
    request = Net::HTTP::Post.new(uri)
    request["Authorization"] = "Bearer #{settings.llm_api_key}"
    request["Content-Type"] = "application/json"
    request.body = {
      model: settings.llm_model,
      messages: [ { role: "user", content: "Reply with OK" } ],
      max_tokens: 5
    }.to_json

    response = Net::HTTP.start(uri.host, uri.port, use_ssl: uri.scheme == "https", open_timeout: 10, read_timeout: 15) do |http|
      http.request(request)
    end

    if response.code.to_i.between?(200, 299)
      { ok: true, model: settings.llm_model }
    else
      { ok: false, error: response.body.to_s.truncate(200) }
    end
  rescue StandardError => e
    { ok: false, error: e.message }
  end
end
