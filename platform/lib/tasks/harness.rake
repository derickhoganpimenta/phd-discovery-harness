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
end
