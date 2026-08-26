# frozen_string_literal: true

class ApiAccessLogBuffer
  MAX_ENTRIES = 200
  TTL = 1.hour.to_i

  class << self
    def append(slug, log)
      entry = log.stringify_keys.merge(
        "id" => next_id(slug),
        "created_at" => Time.current.iso8601
      )
      redis.rpush(buffer_key(slug), entry.to_json)
      redis.ltrim(buffer_key(slug), -MAX_ENTRIES, -1)
      redis.expire(buffer_key(slug), TTL)
      entry.symbolize_keys
    end

    def fetch(slug, after_id: 0)
      redis.lrange(buffer_key(slug), 0, -1).filter_map do |raw|
        entry = JSON.parse(raw)
        entry if entry["id"].to_i > after_id.to_i
      end
    end

    def clear!(slug = nil)
      if slug
        redis.del(buffer_key(slug), seq_key(slug))
      else
        redis.keys("api_access_logs:*").each { |key| redis.del(key) }
        redis.keys("api_access_seq:*").each { |key| redis.del(key) }
      end
    end

    private

    def next_id(slug)
      redis.incr(seq_key(slug))
    end

    def buffer_key(slug)
      "api_access_logs:#{slug}"
    end

    def seq_key(slug)
      "api_access_seq:#{slug}"
    end

    def redis
      @redis ||= Redis.new(url: ENV.fetch("REDIS_URL", "redis://localhost:6379/0"))
    end
  end
end
