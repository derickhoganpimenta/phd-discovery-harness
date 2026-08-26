# frozen_string_literal: true

def harness_aggregate_reports(reports)
  return { count: 0 } if reports.empty?

  op_f1 = reports.map { |r| r.metrics_json.dig("operations", "f1").to_f }
  entity_f1 = reports.map { |r| r.metrics_json.dig("entities", "f1").to_f }
  transition_f1 = reports.map { |r| r.metrics_json.dig("transitions", "f1").to_f }

  {
    count: reports.size,
    operations_f1: harness_stats(op_f1),
    entities_f1: harness_stats(entity_f1),
    transitions_f1: harness_stats(transition_f1),
    ground_truth_version: reports.last.metrics_json["ground_truth_version"]
  }
end

def harness_stats(values)
  mean = values.sum / values.size.to_f
  variance = values.sum { |v| (v - mean)**2 } / values.size.to_f
  { mean: mean.round(4), stdev: Math.sqrt(variance).round(4), min: values.min, max: values.max }
end

namespace :harness do
  desc "Evaluate discovery against ground truth benchmark"
  task :evaluate, [ :slug ] => :environment do |_t, args|
    slug = args[:slug] || ENV["SLUG"]
    abort "Usage: bin/rails harness:evaluate[slug]" unless slug

    target = TargetSystem.find_by!(slug: slug)
    run = target.latest_discovery_run
    abort "No discovery run" unless run

    report = EvaluationService.run!(target_system: target, discovery_run: run)
    puts report.summary
    puts report.metrics_json.to_json
  end

  desc "Batch evaluate with optional N runs aggregation (harness:batch_evaluate[slug,10])"
  task :batch_evaluate, [ :slug, :runs ] => :environment do |_t, args|
    slug = args[:slug] || ENV["SLUG"]
    runs = (args[:runs] || ENV["RUNS"] || 1).to_i

    if slug.present?
      target = TargetSystem.find_by!(slug: slug)
      results = Array.new(runs) do
        run = target.latest_discovery_run
        next unless run&.completed? && run.operational_model

        EvaluationService.run!(target_system: target, discovery_run: run)
      end.compact

      puts JSON.pretty_generate(harness_aggregate_reports(results))
    else
      results = BatchEvaluationService.run!(user: User.first)
      puts JSON.pretty_generate(results)
    end
  end

  desc "Seed the CI/local smoke-pilot target and generated API"
  task seed_smoke: :environment do
    target = GeneratedApiSmokeSeeder.run!
    puts "Seeded #{target.slug} → #{target.normalized_url} (#{target.status})"
  end

  desc "Smoke-test generated APIs with CRUD on Chromium and Google Chrome"
  task :smoke, [ :slug ] => :environment do |_t, args|
    slugs = if args[:slug].present? || ENV["SLUG"].present?
      [ args[:slug].presence || ENV["SLUG"] ]
    else
      TargetSystem.ready.order(:slug).pluck(:slug)
    end
    abort "No ready targets to smoke-test" if slugs.empty?

    failed = false
    slugs.each do |slug|
      target = TargetSystem.find_by!(slug: slug)
      result = GeneratedApiSmoke.run!(target)
      puts JSON.pretty_generate(result)
      unless result[:ok]
        failed = true
        warn "SMOKE FAILED #{slug}"
      end
    end
    abort "One or more generated APIs failed smoke checks" if failed
    puts "SMOKE PASSED (#{slugs.join(', ')})"
  end
end
