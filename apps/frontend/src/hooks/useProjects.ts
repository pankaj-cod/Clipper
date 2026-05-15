/**
 * useProjects — SWR-powered hook for project CRUD.
 */
"use client";

import useSWR from "swr";
import apiClient from "@/lib/api";
import type { Project } from "@/types/api";

const fetcher = (url: string) => apiClient.get(url).then((r) => r.data);

export function useProjects() {
  const { data, error, isLoading, mutate } = useSWR<Project[]>(
    "/projects/",
    fetcher,
    { revalidateOnFocus: false }
  );

  async function createProject(title: string, description?: string) {
    const { data: project } = await apiClient.post<Project>("/projects/", {
      title,
      description,
    });
    mutate();
    return project;
  }

  async function deleteProject(id: string) {
    await apiClient.delete(`/projects/${id}`);
    mutate();
  }

  return {
    projects: data ?? [],
    isLoading,
    error,
    createProject,
    deleteProject,
    refresh: mutate,
  };
}
